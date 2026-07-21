import { render, screen } from "@testing-library/react";
import { StatusBadge } from "./StatusBadge";

test("shows in-custody as a safe, distinct state", () => { render(<StatusBadge state="IN_CUSTODY" />); expect(screen.getByText("In custody")).toHaveClass("status-success"); });
test("does not style a found report as custody", () => { render(<StatusBadge state="FOUND_REPORTED" />); expect(screen.getByText("Found report")).toHaveClass("status-info"); });
