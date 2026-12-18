import { useState } from "react";
import { ActionItem, HighlightedText } from "@/components/ActionCard";
import { WorkstreamLabels, WPLeadsBadge } from "@/components/Badges";
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from "@/components/ui/collapsible";
import { Progress } from "@/components/ui/progress";
import * as PopoverPrimitive from "@radix-ui/react-popover";
import {
  getWorkPackageRating,
  RATING_MAX,
  RATING_TOOLTIPS,
} from "@/constants/workPackageRatings";
import {
  actionMatchesProductMonths,
  actionMatchesProductCategories,
} from "@/lib/productsTimeline";

import type { WorkPackage, WorkPackageAction } from "@/types";
import { ChevronDown, FileText, Menu } from "lucide-react";

// Native title tooltips don't open on touch devices, so tap toggles a popover
// while mouse hover still opens it on desktop.
function RatingTooltip({
  text,
  children,
}: {
  text: string;
  children: React.ReactNode;
}) {
  const [open, setOpen] = useState(false);
  const [first, ...rest] = text.split("\n");

  return (
    <PopoverPrimitive.Root open={open} onOpenChange={setOpen}>
      <PopoverPrimitive.Trigger asChild>
        <div
          role="button"
          tabIndex={0}
          className="flex shrink-0 cursor-help items-center gap-3 outline-none"
          onPointerEnter={(e) => e.pointerType === "mouse" && setOpen(true)}
          onPointerLeave={(e) => e.pointerType === "mouse" && setOpen(false)}
        >
          {children}
        </div>
      </PopoverPrimitive.Trigger>
      <PopoverPrimitive.Portal>
        <PopoverPrimitive.Content
          side="top"
          sideOffset={6}
          collisionPadding={8}
          onOpenAutoFocus={(e) => e.preventDefault()}
          className="z-50 max-w-sm rounded-sm bg-black px-2 py-1 text-xs leading-snug text-white shadow-sm"
        >
          <p className="font-semibold">{first}</p>
          {rest.map((line) => (
            <p key={line}>{line}</p>
          ))}
        </PopoverPrimitive.Content>
      </PopoverPrimitive.Portal>
    </PopoverPrimitive.Root>
  );
}

interface WorkPackageActionsProps {
  actions: WorkPackageAction[];
  workPackageNumber: number | "";
  searchQuery?: string;
  selectedActionStatus?: string[];
  selectedProductMonth?: string[];
  selectedProductType?: string[];
}

/**
 * Helper to check if an action matches the search query
 */
function actionMatchesSearch(
  action: WorkPackageAction,
  query: string,
): boolean {
  if (!query.trim()) return true;
  const lowerQuery = query.toLowerCase();
  const queryWords = lowerQuery.split(/\s+/);
  return (
    action.text.toLowerCase().includes(lowerQuery) ||
    (action.subActionDetails?.toLowerCase().includes(lowerQuery) ?? false) ||
    queryWords.some((w) => w === String(action.actionNumber))
  );
}

/**
 * Helper to check if an action matches the status filter
 */
function actionMatchesStatus(
  action: WorkPackageAction,
  selectedStatuses: string[],
): boolean {
  if (selectedStatuses.length === 0) return true;
  const actionStatusLower = action.actionStatus?.toLowerCase() || "";
  return selectedStatuses.some(
    (status) => status.toLowerCase() === actionStatusLower,
  );
}
function WorkPackageActions({
  actions,
  workPackageNumber,
  searchQuery = "",
  selectedActionStatus = [],
  selectedProductMonth = [],
  selectedProductType = [],
}: WorkPackageActionsProps) {
  const [showUnmatched, setShowUnmatched] = useState(false);

  if (actions.length === 0) {
    return (
      <div className="rounded-[6px] border border-slate-200 bg-white p-4.25">
        <p className="text-xs leading-tight font-normal text-slate-900 sm:text-sm">
          No actions available
        </p>
      </div>
    );
  }

  const hasActiveSearch = searchQuery.trim().length > 0;
  const hasActiveStatusFilter = selectedActionStatus.length > 0;
  const hasActiveProductMonthFilter = selectedProductMonth.length > 0;
  const hasActiveProductTypeFilter = selectedProductType.length > 0;
  const hasActiveFilter =
    hasActiveSearch ||
    hasActiveStatusFilter ||
    hasActiveProductMonthFilter ||
    hasActiveProductTypeFilter;

  const actionMatchesAll = (action: WorkPackageAction) =>
    actionMatchesSearch(action, searchQuery) &&
    actionMatchesStatus(action, selectedActionStatus) &&
    actionMatchesProductMonths(
      action.actionNumber,
      workPackageNumber,
      selectedProductMonth,
    ) &&
    actionMatchesProductCategories(
      action.actionNumber,
      workPackageNumber,
      selectedProductType,
    );

  const matchedActions = hasActiveFilter
    ? actions.filter(actionMatchesAll)
    : actions;
  const unmatchedActions = hasActiveFilter
    ? actions.filter((a) => !actionMatchesAll(a))
    : [];

  return (
    <div className="flex flex-col gap-2">
      {/* Display matched actions */}
      {matchedActions.map((action, idx) => (
        <ActionItem
          key={`${workPackageNumber}-${action.actionNumber}-${action.text}-${idx}`}
          action={action}
          workPackageNumber={workPackageNumber}
          searchQuery={searchQuery}
          isSearchMatch={true}
        />
      ))}

      {/* Show unmatched actions toggle button */}
      {unmatchedActions.length > 0 && (
        <>
          <button
            onClick={() => setShowUnmatched(!showUnmatched)}
            className="flex w-full items-center gap-2 rounded-lg border border-dashed border-slate-300 bg-slate-50 px-4 py-2.5 text-xs font-medium text-slate-500 transition-all hover:border-slate-400 hover:bg-slate-100 hover:text-slate-600 sm:text-sm"
          >
            <ChevronDown
              className={`h-4 w-4 transition-transform duration-200 ${showUnmatched ? "rotate-180" : ""}`}
            />
            {showUnmatched
              ? "Hide other actions"
              : `Show ${unmatchedActions.length} other action${unmatchedActions.length === 1 ? "" : "s"}`}
          </button>

          {/* Unmatched actions - conditionally rendered */}
          {showUnmatched && (
            <div className="flex flex-col gap-2 pt-2 opacity-70">
              {unmatchedActions.map((action, idx) => (
                <ActionItem
                  key={`${workPackageNumber}-${action.actionNumber}-${action.text}-unmatched-${idx}`}
                  action={action}
                  workPackageNumber={workPackageNumber}
                  searchQuery={searchQuery}
                  isSearchMatch={false}
                />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

interface WorkPackageItemProps {
  workPackage: WorkPackage;
  isOpen: boolean;
  onToggle: () => void;
  collapsibleKey: string;
  onSelectLead?: (lead: string[]) => void;
  onSelectWorkstream?: (workstream: string[]) => void;
  showProgress?: boolean;
  searchQuery?: string;
  selectedActions?: string[];
  selectedTeamMembers?: string[];
  selectedActionStatus?: string[];
  selectedProductMonth?: string[];
  selectedProductType?: string[];
  originalActionsCount?: number;
}

export function WorkPackageItem({
  workPackage: wp,
  isOpen,
  onToggle,
  onSelectLead,
  onSelectWorkstream,
  showProgress = false,
  searchQuery = "",
  selectedActionStatus = [],
  selectedProductMonth = [],
  selectedProductType = [],
}: WorkPackageItemProps) {
  // Calculate animation duration: base 150ms + 30ms per action, capped at 400ms
  const collapsibleDuration = Math.min(150 + wp.actions.length * 30, 400);

  const rating = getWorkPackageRating(wp.number);

  return (
    <Collapsible open={isOpen} onOpenChange={onToggle}>
      <div
        className="group relative mb-20 rounded-[6px] bg-slate-100 transition-colors last:mb-0 hover:bg-[#E0F5FF]"
        style={
          {
            "--collapsible-duration": `${collapsibleDuration}ms`,
          } as React.CSSProperties
        }
      >
        {isOpen && (
          <div className="pointer-events-none absolute top-0 bottom-0 left-0 z-10 w-1 rounded-l-[6px] bg-un-blue" />
        )}
        <CollapsibleTrigger
          className={`flex w-full flex-col items-start rounded-[6px] border-0 px-4 py-3 hover:no-underline sm:px-6 sm:py-4 ${
            isOpen ? "rounded-b-none" : ""
          }`}
        >
          {/* Work Package Title */}
          <div className="mb-2 min-w-0 pr-20 text-left sm:pr-24 md:pr-8">
            {wp.number ? (
              <>
                <div className="flex flex-wrap items-center gap-3">
                  <span className="text-xs leading-5 font-medium tracking-wider text-slate-500 uppercase sm:text-sm">
                    Work package {wp.number}
                  </span>
                  {/* Progress Bar */}
                  {showProgress && (
                    <div className="flex min-w-30 flex-1 items-center gap-2">
                      <div className="relative max-w-50 flex-1">
                        <Progress value={0} className="h-1.5" />
                        <div className="absolute top-0 left-0 h-1.5 w-0.5 rounded-l-full bg-un-blue" />
                      </div>
                      <span className="text-[10px] font-semibold whitespace-nowrap text-un-blue sm:text-xs">
                        0%
                      </span>
                    </div>
                  )}
                </div>
                <h2 className="mt-1 text-base leading-6 font-semibold text-slate-900 sm:text-xl sm:leading-7">
                  <HighlightedText text={wp.name} query={searchQuery} />
                </h2>
              </>
            ) : (
              <h2 className="text-base leading-6 font-semibold text-slate-900 sm:text-xl sm:leading-7">
                <HighlightedText text={wp.name} query={searchQuery} />
              </h2>
            )}
          </div>

          {/* Objective from progress report */}
          {wp.objective && (
            <div className="mb-3 flex items-stretch gap-2.5 text-left sm:mb-4">
              <div className="w-0.75 shrink-0 rounded-full bg-un-blue" />
              <p className="py-0.5 text-xs leading-snug font-medium text-slate-900 sm:text-sm md:text-base">
                <span className="font-semibold text-un-blue">Objective:</span>{" "}
                <HighlightedText
                  text={wp.objective}
                  query={searchQuery}
                />
              </p>
            </div>
          )}

          {/* Progress summary - only when expanded */}
          {/* {isOpen && wp.progressToDate && (
            <div className="mb-3 rounded-lg border border-slate-200 bg-white px-4 pt-3 pb-4 text-left sm:mb-4 sm:px-5 sm:pt-3.5 sm:pb-5">
              <span className="text-[10px] font-semibold tracking-wider text-slate-500 uppercase sm:text-xs">Progress</span>
              <p className="mt-1 text-xs leading-snug text-slate-700 sm:text-sm">
                {wp.progressToDate}
              </p>
            </div>
          )} */}

          {/* Report Labels and Work Package Leads */}
          <div className="flex w-full flex-wrap items-center gap-1.5">
            {/* Workstream Labels */}
            <WorkstreamLabels
              report={wp.report}
              onSelectWorkstream={onSelectWorkstream}
            />

            {/* Separator */}
            {wp.report.some((r) => ["WS1", "WS2", "WS3"].includes(r)) &&
              wp.leads.length > 0 && <span className="text-slate-300">•</span>}

            {/* Work Package Leads */}
            <WPLeadsBadge leads={wp.leads} onSelect={onSelectLead} />
          </div>
        </CollapsibleTrigger>

        {/* Ratings */}
        <div className="px-4 sm:px-6">
          <div className="w-full border-t border-slate-200" />
          <div className="flex flex-nowrap items-center justify-between gap-4 overflow-x-auto py-3">
            {(
              [
                ["Design", rating.design, RATING_TOOLTIPS.design, "bg-un-blue", "bg-un-blue/25", "text-un-blue"],
                ["Decisions", rating.decisions, RATING_TOOLTIPS.decisions, "bg-un-blue", "bg-un-blue/25", "text-un-blue"],
                ["Delivery", rating.delivery, RATING_TOOLTIPS.delivery, "bg-un-blue", "bg-un-blue/25", "text-un-blue"],
              ] as const
            ).map(([label, value, tooltip, barOn, barOff, textColor]) => (
              <RatingTooltip key={label} text={tooltip}>
                <span className="text-sm font-semibold whitespace-nowrap text-slate-500 sm:text-base">
                  {label}
                </span>
                {typeof value === "number" ? (
                  <div
                    className="flex items-center gap-1"
                    role="img"
                    aria-label={`${label} rating ${value} out of ${RATING_MAX}`}
                  >
                    {Array.from({ length: RATING_MAX }).map((_, i) => (
                      <div
                        key={i}
                        className={`h-1.5 w-6 rounded-[1px] ${
                          i < value ? barOn : barOff
                        }`}
                      />
                    ))}
                  </div>
                ) : (
                  <span
                    className={`text-sm font-light whitespace-nowrap sm:text-base ${textColor}`}
                  >
                    {value ?? "N/A"}
                  </span>
                )}
              </RatingTooltip>
            ))}
          </div>
        </div>

        {/* Top-right buttons */}
        <div className="absolute top-3 right-3 flex items-center gap-1.5">
          {wp.pdfPage && (
            <a
              href={`/data/progress/wp${wp.number}.pdf`}
              target="_blank"
              rel="noopener noreferrer"
              className="!flex !size-9 !max-h-9 !min-h-9 !max-w-9 !min-w-9 items-center justify-center rounded-md bg-slate-500 !p-0 text-white transition-colors hover:bg-slate-600 sm:!h-auto sm:!max-h-none sm:!min-h-0 sm:!w-auto sm:!max-w-none sm:!min-w-0 sm:gap-1.5 sm:rounded-[6px] sm:!px-3 sm:!py-1.5"
              aria-label="Progress report PDF"
              onClick={(e) => e.stopPropagation()}
            >
              <FileText className="size-4 shrink-0 sm:size-3.5" aria-hidden="true" />
              <span className="hidden text-sm font-medium sm:inline" aria-hidden="true">PDF</span>
            </a>
          )}
          <button
            type="button"
            className="!flex !size-9 !max-h-9 !min-h-9 !max-w-9 !min-w-9 items-center justify-center rounded-md bg-slate-500 !p-0 text-white transition-colors hover:bg-slate-600 sm:!h-auto sm:!max-h-none sm:!min-h-0 sm:!w-auto sm:!max-w-none sm:!min-w-0 sm:gap-1.5 sm:rounded-[6px] sm:!px-3 sm:!py-1.5"
            aria-label="Details"
            onClick={(e) => {
              e.preventDefault();
              e.stopPropagation();
              onToggle();
            }}
          >
            <Menu className="size-4 shrink-0 sm:size-3.5" aria-hidden="true" />
            <span className="hidden text-sm font-medium sm:inline" aria-hidden="true">Details</span>
          </button>
        </div>

        {/* Collapsible Content */}
        <CollapsibleContent className="px-4 pb-4 sm:px-6 sm:pb-6">
          <div className="pt-2">
            <WorkPackageActions
              actions={wp.actions}
              workPackageNumber={wp.number}
              searchQuery={searchQuery}
              selectedActionStatus={selectedActionStatus}
              selectedProductMonth={selectedProductMonth}
              selectedProductType={selectedProductType}
            />
          </div>
        </CollapsibleContent>
      </div>
    </Collapsible>
  );
}
