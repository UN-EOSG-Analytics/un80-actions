import json
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

import pandas as pd


class ProductNameParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.list_items = []
        self.current_item = None
        self.plain_text = []
        self.current_anchor = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "li":
            self.current_item = {"segments": [], "plain": [], "parts": []}
        elif tag == "a":
            attributes = dict(attrs)
            href = unescape(attributes.get("href", "")).strip()
            self.current_anchor = {"text": [], "url": href or None}
        elif tag == "br" and self.current_item is None and self.current_anchor is None:
            self.plain_text.append(" ")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "a" and self.current_anchor is not None:
            name = " ".join("".join(self.current_anchor["text"]).split())
            if name:
                product = {
                    "name": unescape(name),
                    "url": self.current_anchor["url"],
                }
                if self.current_item is not None:
                    self.current_item["segments"].append(product)
                    self.current_item["parts"].append(
                        {"type": "link", "text": unescape(name), "url": product["url"]}
                    )
                else:
                    self.list_items.append(product)
            self.current_anchor = None
        elif tag == "li" and self.current_item is not None:
            segments = self.current_item["segments"]
            plain = " ".join("".join(self.current_item["plain"]).split())
            parts = self.current_item["parts"]
            linked_urls = {
                part["url"] for part in parts
                if part["type"] == "link" and part["url"]
            }
            if len(linked_urls) == 1:
                name = "".join(part["text"] for part in parts).strip()
                if name:
                    segments = [{"name": unescape(name), "url": next(iter(linked_urls))}]
            elif not segments and plain:
                segments = [{"name": unescape(plain), "url": None}]
            if segments:
                self.list_items.extend(segments)
            self.current_item = None
        elif tag in {"div", "p"} and self.current_item is None and self.current_anchor is None:
            self.plain_text.append(" ")

    def handle_data(self, data):
        text = unescape(data)
        if self.current_anchor is not None:
            self.current_anchor["text"].append(text)
        elif self.current_item is not None:
            self.current_item["plain"].append(text)
            self.current_item["parts"].append({"type": "text", "text": text})
        else:
            self.plain_text.append(text)


def extract_product_names(value):
    if pd.isna(value):
        return []

    text = str(value).strip()
    if not text:
        return []

    parser = ProductNameParser()
    parser.feed(text)
    parser.close()

    products = parser.list_items
    if not products:
        plain_text = " ".join("".join(parser.plain_text).split())
        if plain_text:
            products = [{"name": plain_text, "url": None}]

    unique = []
    seen = set()
    for product in products:
        name = product["name"].strip()
        if not name or name == "-":
            continue
        key = (name, product["url"])
        if key not in seen:
            seen.add(key)
            unique.append(product)

    return unique


def keep_published_values(df, column, published_path):
    """Fill a column that arrived completely empty from the last published data."""
    if column in df.columns and df[column].notna().any():
        return
    if not published_path.exists():
        return

    action_fields = ["report", "work_package_number", "action_number"]

    def key(row, fields):
        return tuple(" ".join(str(row.get(field) or "").split()) for field in fields)

    published = json.loads(published_path.read_text(encoding="utf-8"))
    by_row = {
        key(row, action_fields + ["sub_action_details"]): row.get(column)
        for row in published
    }
    by_action = {}
    for row in published:
        by_action.setdefault(key(row, action_fields), []).append(row.get(column))

    values = []
    for row in df.to_dict("records"):
        value = by_row.get(key(row, action_fields + ["sub_action_details"]))
        # Sub-action text may have been edited; only fall back when unambiguous.
        candidates = by_action.get(key(row, action_fields), [])
        if value is None and len(candidates) == 1:
            value = candidates[0]
        values.append(value)
    df[column] = pd.Series(values, index=df.index, dtype="object")

    print(
        f"⚠️  Warning: '{column}' is empty in the export; kept published values "
        f"for {df[column].notna().sum()} of {len(df)} records"
    )


# Paths
input_path = Path("data/input/actions_raw.json")
output_path = Path("public/data/actions.json")

# Load JSON
with open(input_path, "r", encoding="utf-8") as f:
    data = json.load(f)


# Convert to DataFrame
df = pd.DataFrame(data)

print(f"\nLoaded {len(df)} records from {input_path}")

# Replace empty strings with None for proper null handling
df = df.replace("", None)

# Remove empty export rows before adding derived fields.
df = df.dropna(how="all")
if len(df) != 90:
    raise AssertionError(f"Expected 90 non-empty records, got {len(df)}.")

# Power Automate exports product_name as SharePoint rich HTML.
# Convert it into plain product names before generating the dashboard JSON.
if "product_name" in df.columns:
    df["written_products"] = df["product_name"].apply(extract_product_names)

# The export intermittently drops this column; don't block the refresh or wipe it.
keep_published_values(df, "action_entities", output_path)

# Assert no column is completely null (indicates error on Power Automate export)
allowed_all_null_columns = {"upcoming_milestone"}
for col in df.columns:
    if col not in allowed_all_null_columns and df[col].isnull().all():
        raise AssertionError(
            f"Power Automate Issue: Column '{col}' is completely null."
        )

##############################################################################

# Process date columns
date_columns = [
    "first_milestone_deadline",
    "final_milestone_deadline",
    "delivery_date",
]  # Add other date columns here if needed

for col in date_columns:
    if col in df.columns:
        # Convert to numeric first, coercing non-numeric to NaN
        df[col] = pd.to_numeric(df[col], errors="coerce")

        # Convert Excel dates to datetime
        df[col] = pd.to_datetime(
            df[col], origin="1899-12-30", unit="D", errors="coerce"
        )

        # Format as ISO 8601 date string (YYYY-MM-DD)
        df[col] = df[col].dt.strftime("%Y-%m-%d").fillna("")

# Process list columns (semicolon-separated strings)
list_columns = [
    "work_package_leads",
    "action_leads",
    "un_budget",
    "ms_body",
]

for col in list_columns:
    if col in df.columns:
        df[col] = df[col].apply(
            lambda x: [item.strip() for item in str(x).split(";") if item.strip()]
            if pd.notna(x) and str(x).strip()
            else []
        )

# Process boolean columns (Yes/No to true/false)
boolean_columns = ["big_ticket"]

for col in boolean_columns:
    if col in df.columns:
        df[col] = df[col].apply(
            lambda x: True
            if str(x).strip().lower() == "yes"
            else False
            if str(x).strip().lower() == "no"
            else None
        )

# Clean all string columns (squish whitespace, strip, handle nulls)
for col in df.columns:
    # Skip columns we've already processed or that aren't object type
    if (
        col not in date_columns
        and col not in list_columns
        and col not in boolean_columns
        and col != "written_products"
        and df[col].dtype == "object"
    ):
        df[col] = df[col].apply(
            lambda x: " ".join(str(x).split())
            if pd.notna(x) and str(x).strip()
            else None
        )

# Replace empty strings with None for proper null handling in JSON
df = df.replace("", None)

##############################################################################

## Data Validation ##


# Identify subactions (actions that should not be displayed on dashboard)
# Subactions are duplicate entries with the same action_number, work_package_number, and report
# We keep the first occurrence (or one with document_paragraph if any has it) and mark others as subactions
# IMPORTANT: This must be done BEFORE sorting to preserve the original order within each action group
def identify_subactions(df):
    df = df.copy()
    df["is_subaction"] = False

    # Group by action_number, work_package_number, and report
    grouped = df.groupby(["action_number", "work_package_number", "report"])

    for (action_num, wp_num, report), group in grouped:
        if len(group) > 1:
            # Multiple entries for the same action - identify which ones are subactions
            # Priority: keep entries with document_paragraph, then keep first occurrence (by original index order)
            group_indices = group.index.tolist()

            # Check if any have document_paragraph
            has_doc_para = group["document_paragraph"].notna() & (
                group["document_paragraph"].astype(str).str.strip() != ""
            )

            if has_doc_para.any():
                # Keep entries with document_paragraph, mark others as subactions
                keep_indices = group[has_doc_para].index.tolist()
                subaction_indices = [
                    idx for idx in group_indices if idx not in keep_indices
                ]
            else:
                # No document_paragraph in any - keep first (by original index order), mark rest as subactions
                keep_index = group_indices[0]
                subaction_indices = group_indices[1:]

            # Mark subactions
            df.loc[subaction_indices, "is_subaction"] = True

    return df["is_subaction"]


# Add is_subaction column BEFORE sorting to preserve original order
df["is_subaction"] = identify_subactions(df)

# Sort by work_package_number then action_number ascending
# Convert sorting columns to integers before sorting
df["work_package_number"] = (
    pd.to_numeric(df["work_package_number"], errors="coerce").fillna(0).astype(int)
)
df["action_number"] = (
    pd.to_numeric(df["action_number"], errors="coerce").fillna(0).astype(int)
)

df = df.sort_values(by=["work_package_number", "action_number"], ascending=[True, True])

# Debug: Print subaction detection results
num_subactions = df["is_subaction"].sum()
print(
    f"\n📊 Subaction detection: {num_subactions} subactions found out of {len(df)} total actions"
)

# If we didn't detect exactly 5 subactions, show which ones were detected for debugging
if num_subactions != 5:
    print(f"⚠️  Warning: Expected 5 subactions but detected {num_subactions}")
    if num_subactions > 0:
        print("Detected subactions:")
        subactions = df[df["is_subaction"]]
        for idx, row in subactions.iterrows():
            print(
                f"  - Action {row['action_number']} in WP {row['work_package_number']} ({row['report']})"
            )

# Expected counts from UI DataCards (excluding subactions)
EXPECTED_WORKSTREAMS = 3
EXPECTED_WORK_PACKAGES = 31
EXPECTED_ACTIONS = 85  # 90 total - 5 subactions
EXPECTED_LEADS = 34

# Calculate actual counts (excluding subactions for actions count)
df_non_subactions = df[~df["is_subaction"]]
actual_workstreams = df["report"].nunique()
actual_work_packages = df["work_package_number"].nunique()
actual_actions = len(df_non_subactions)  # Count only non-subactions
actual_leads = df["work_package_leads"].explode().nunique()

# Validate counts
validation_errors = []

if actual_workstreams != EXPECTED_WORKSTREAMS:
    validation_errors.append(
        f"Workstreams count mismatch! Expected {EXPECTED_WORKSTREAMS}, got {actual_workstreams}"
    )

if actual_work_packages != EXPECTED_WORK_PACKAGES:
    validation_errors.append(
        f"Work Packages count mismatch! Expected {EXPECTED_WORK_PACKAGES}, got {actual_work_packages}"
    )

if actual_actions != EXPECTED_ACTIONS:
    validation_errors.append(
        f"Actions count mismatch! Expected {EXPECTED_ACTIONS}, got {actual_actions}"
    )

if actual_leads != EXPECTED_LEADS:
    validation_errors.append(
        f"UN System Leaders count mismatch! Expected {EXPECTED_LEADS}, got {actual_leads}"
    )

# Raise error if validation fails
if validation_errors:
    error_message = "\n" + "=" * 60 + "\n"
    error_message += "DATA VALIDATION FAILED\n"
    error_message += "=" * 60 + "\n"
    for error in validation_errors:
        error_message += f"❌ {error}\n"
    error_message += "=" * 60
    raise AssertionError(error_message)

print("\n✓ All data counts match expected values")

##############################################################################

## Manual Override Guard ##

# Statuses that were set by hand in public/data/actions.json because the Excel
# workbook had not caught up. Regenerating from the workbook would silently
# revert them, so fail loudly instead of writing the file.
# Remove an entry once the workbook agrees (the check then passes by itself) or
# once the override is no longer wanted.
MANUAL_STATUS_OVERRIDES = {
    84: "Decision taken",
    86: "Decision taken",
    87: "Decision taken",
}

override_conflicts = []

for action_number, expected_status in MANUAL_STATUS_OVERRIDES.items():
    rows = df_non_subactions[df_non_subactions["action_number"] == action_number]
    if rows.empty:
        override_conflicts.append(
            f"Action {action_number}: overridden here but missing from the workbook export"
        )
        continue
    for actual_status in rows["public_action_status"]:
        if actual_status != expected_status:
            override_conflicts.append(
                f"Action {action_number}: workbook says {actual_status!r}, "
                f"repo override says {expected_status!r}"
            )

if override_conflicts:
    error_message = "\n" + "=" * 60 + "\n"
    error_message += "MANUAL OVERRIDE CONFLICT\n"
    error_message += "=" * 60 + "\n"
    for conflict in override_conflicts:
        error_message += f"❌ {conflict}\n"
    error_message += "=" * 60 + "\n"
    error_message += (
        "public/data/actions.json was edited by hand and regenerating from the\n"
        "workbook would revert it. Nothing has been written. Resolve by either:\n"
        "  - setting public_action_status in the Excel workbook (preferred), or\n"
        "  - deleting the entry from MANUAL_STATUS_OVERRIDES in this script,\n"
        "    which lets the workbook win."
    )
    raise AssertionError(error_message)

if MANUAL_STATUS_OVERRIDES:
    print(
        f"\n✓ Workbook agrees with all {len(MANUAL_STATUS_OVERRIDES)} manual status "
        "override(s) — they are now redundant and can be deleted from this script"
    )

##############################################################################

## Export ##

# Ensure output folder exists
output_path.parent.mkdir(parents=True, exist_ok=True)

# Save cleaned JSON
df.to_json(output_path, orient="records", force_ascii=False, indent=2)

# Write last-updated timestamp for the dashboard header
last_updated_path = output_path.parent / "last-updated.json"
last_updated_path.write_text(
    json.dumps({"lastUpdated": datetime.now(timezone.utc).isoformat()}),
    encoding="utf-8",
)
print(f"✓ Last updated written to {last_updated_path.resolve()}")

print(f"✓ Cleaned JSON written to {output_path.resolve()}")
print(
    f"✓ Processed {len(df)} records ({len(df_non_subactions)} actions, {df['is_subaction'].sum()} subactions)"
)
