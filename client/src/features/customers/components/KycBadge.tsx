import { Badge } from "../../../components/ui/Badge";
import { capitalize } from "../../../lib/format";
import type { KycStatus } from "../types";

const TONES = {
  verified: "green",
  pending: "amber",
  submitted: "blue",
  rejected: "red",
} as const;

export function KycBadge({ status }: { status: KycStatus }) {
  return <Badge tone={TONES[status]}>{capitalize(status)}</Badge>;
}
