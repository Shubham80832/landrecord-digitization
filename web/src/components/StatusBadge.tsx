import type { RecordStatus } from "../types";

const LABELS: Record<RecordStatus, string> = {
  auto_accepted: "Accepted",
  pending_review: "Needs review",
  approved: "Approved",
  rejected: "Rejected",
};

export default function StatusBadge({ status }: { status: RecordStatus }) {
  return <span className={`badge badge-${status}`}>{LABELS[status]}</span>;
}

export { LABELS };
