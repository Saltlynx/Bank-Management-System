import { Badge } from "../../../components/ui/Badge";
import { capitalize } from "../../../lib/format";
import type { AccountStatus } from "../types";

const TONES = { active: "green", frozen: "amber", closed: "slate" } as const;

export function AccountStatusBadge({ status }: { status: AccountStatus }) {
  return <Badge tone={TONES[status]}>{capitalize(status)}</Badge>;
}
