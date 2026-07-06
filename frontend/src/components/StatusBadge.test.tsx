import { render, screen } from "@testing-library/react";
import { StatusBadge } from "./StatusBadge";

test("status is communicated with text and not color alone", () => {
  render(<StatusBadge state="IN_CUSTODY" />);
  expect(screen.getByText(/Held at Campus Security/)).toBeInTheDocument();
});
