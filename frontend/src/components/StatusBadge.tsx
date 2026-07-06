import { CUSTODY_LABELS, CUSTODY_TONES, type CustodyState } from "@/lib/domain";
import { Icon } from "./ui";

const TONE_ICONS: Record<string, string> = {
  neutral: "radio_button_checked",
  warning: "pending_actions",
  success: "verified_user",
  danger: "report",
  info: "info",
};

export function StatusBadge({ state }: { state: CustodyState }) {
  const tone = CUSTODY_TONES[state];
  return <span className={`status status-${tone}`}><Icon name={TONE_ICONS[tone]} filled />{CUSTODY_LABELS[state]}</span>;
}
