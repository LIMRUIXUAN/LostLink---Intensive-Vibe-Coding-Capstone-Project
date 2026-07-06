import { CUSTODY_LABELS, isMatchEligible } from "./domain";

test("only custody-eligible states can render a possible match", () => {
  expect(isMatchEligible("IN_CUSTODY")).toBe(true);
  expect(isMatchEligible("HANDOVER_PENDING")).toBe(false);
  expect(isMatchEligible("EXPIRED_UNVERIFIED")).toBe(false);
  expect(isMatchEligible("RELEASED")).toBe(false);
});

test("canonical state labels cover all eleven backend states", () => {
  expect(Object.keys(CUSTODY_LABELS)).toHaveLength(11);
  expect(CUSTODY_LABELS.RELEASED).toBe("Released by staff");
});
