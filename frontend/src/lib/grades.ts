// Grades keep the codes of the former four-step scale, so stored data stays
// valid: 1 = erfüllt, 3 = teilweise, 4 = nicht erfüllt. A stored 2 counts as
// erfüllt and is only rewritten if the teacher changes it.
export const GRADE_OPTIONS = [
  ["", "—"],
  ["1", "erfüllt"],
  ["3", "teilweise"],
  ["4", "nicht erfüllt"],
  ["ne", "ne"],
];

export const shownGrade = (grade: string) => (grade === "2" ? "1" : grade);
