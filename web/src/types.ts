export type Role = "admin" | "operator" | "reviewer" | "viewer";
export type Permission =
  | "users:manage" | "documents:write" | "records:read" | "records:write"
  | "records:decide" | "audit:read" | "dashboard:read" | "export:run";

export const ROLE_PERMISSIONS: Record<Role, Permission[]> = {
  admin: ["users:manage", "documents:write", "records:read", "records:write",
    "records:decide", "audit:read", "dashboard:read", "export:run"],
  operator: ["documents:write", "records:read", "records:write", "dashboard:read", "export:run"],
  reviewer: ["records:read", "records:write", "records:decide", "audit:read", "dashboard:read"],
  viewer: ["records:read", "dashboard:read"],
};

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: Role;
  district: string | null;
  is_active: boolean;
}

export type RecordStatus = "auto_accepted" | "pending_review" | "approved" | "rejected";

export interface RecordFields {
  state: string | null;
  district: string | null;
  tehsil: string | null;
  village: string | null;
  survey_number: string | null;
  khasra_number: string | null;
  khata_number: string | null;
  plot_area_sqm: number | null;
  land_classification: string | null;
  owner_name: string | null;
  ownership_type: string | null;
  mutation_reference: string | null;
  registration_number: string | null;
}

export interface LandRecordView {
  id: string;
  document_id: string;
  source_document: string | null;
  status: RecordStatus;
  data: Partial<RecordFields>;
  field_confidence: Record<string, number>;
  validation_errors: string[];
  corrected: boolean;
  exported: boolean;
  reviewed_by: string | null;
  reviewed_at: string | null;
  updated_at: string;
}

export interface DocumentView {
  id: string;
  filename: string;
  content_type: string;
  state: string;
  status: "uploaded" | "processed" | "failed";
  error: string | null;
  ocr_confidence: number | null;
  created_at: string;
  record_id: string | null;
}

export interface Dashboard {
  records_total: number;
  by_status: Record<RecordStatus, number>;
  pending_review: number;
  documents_total: number;
  documents_failed: number;
  extraction_accuracy: number | null;
  avg_ocr_confidence: number | null;
  by_district: { state: string | null; district: string | null; total: number; ready: number }[];
  top_errors: { message: string; count: number }[];
}

export interface AuditEvent {
  id: number;
  actor_id: string | null;
  action: string;
  entity: string;
  entity_id: string | null;
  detail: Record<string, unknown>;
  created_at: string;
}
