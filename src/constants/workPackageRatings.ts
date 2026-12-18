// A number is a 1-4 score; a string is a status shown instead of bars; null means not rated
export type RatingValue = number | string | null;

export interface WorkPackageRating {
  design: RatingValue;
  decisions: RatingValue;
  delivery: RatingValue;
}

export const RATING_MAX = 4;

const RATING_SCALE_LINES = [
  "1 – Initial",
  "2 – Partial",
  "3 – Advanced",
  "4 – Completed for the planned scope",
];

export const RATING_TOOLTIPS = {
  design: ["The approach has been developed.", ...RATING_SCALE_LINES].join("\n"),
  decisions: [
    "The responsible authorities have agreed.",
    ...RATING_SCALE_LINES,
  ].join("\n"),
  delivery: [
    "The planned approach has been delivered.",
    ...RATING_SCALE_LINES,
  ].join("\n"),
};

export const EMPTY_RATING: WorkPackageRating = {
  design: null,
  decisions: null,
  delivery: null,
};

const done = "Assessment completed";

// Static ratings keyed by work package number
export const WORK_PACKAGE_RATINGS: Record<number, WorkPackageRating> = {
  1: { design: 4, decisions: 2, delivery: 2 },
  2: { design: 4, decisions: 4, delivery: 3 },
  3: { design: 4, decisions: 2, delivery: done },
  4: { design: 4, decisions: 2, delivery: done },
  5: { design: 4, decisions: 3, delivery: 2 },
  6: { design: 4, decisions: 3, delivery: 1 },
  7: { design: 4, decisions: 4, delivery: 3 },
  8: { design: 4, decisions: 4, delivery: 3 },
  9: { design: 4, decisions: 4, delivery: 4 },
  10: { design: 4, decisions: 2, delivery: done },
  11: { design: 4, decisions: 3, delivery: 3 },
  12: { design: 4, decisions: 3, delivery: 1 },
  13: { design: 4, decisions: 4, delivery: 3 },
  14: { design: 4, decisions: 3, delivery: 3 },
  15: { design: 4, decisions: 3, delivery: 2 },
  16: { design: 4, decisions: 4, delivery: 3 },
  17: { design: 4, decisions: 4, delivery: 3 },
  18: { design: 4, decisions: 2, delivery: "Recommendations issued" },
  19: { design: 4, decisions: 4, delivery: 3 },
  20: { design: 4, decisions: 4, delivery: 3 },
  21: { design: 4, decisions: 3, delivery: "Action plan issued" },
  22: { design: 4, decisions: 4, delivery: 3 },
  23: { design: 3, decisions: 3, delivery: 2 },
  24: { design: 3, decisions: 2, delivery: 2 },
  25: { design: 3, decisions: 3, delivery: 2 },
  26: { design: null, decisions: null, delivery: "Standing offer of support" },
  27: { design: 4, decisions: 2, delivery: "Proposals issued" },
  28: { design: 3, decisions: 3, delivery: 2 },
  29: { design: 4, decisions: 4, delivery: 4 },
  30: { design: 4, decisions: 3, delivery: 3 },
  31: { design: 4, decisions: 4, delivery: 3 },
};

export function getWorkPackageRating(
  workPackageNumber: number | "",
): WorkPackageRating {
  if (workPackageNumber === "") return EMPTY_RATING;
  return WORK_PACKAGE_RATINGS[workPackageNumber] ?? EMPTY_RATING;
}
