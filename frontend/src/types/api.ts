export type Decision = "PASS" | "REVIEW" | "REJECT" | "ERROR";
export type SourceType = "image" | "video" | "camera";
export type Severity = "low" | "medium" | "high";

export interface BoundingBox {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface DetectionOut {
  id: number;
  class_id: number;
  class_name: string;
  confidence: number;
  bbox: BoundingBox;
  severity: Severity;
  mask: string | null;
}

export interface InspectionListItem {
  id: string;
  created_at: string;
  source_type: SourceType;
  product_type: string;
  decision: Decision;
  status: string;
  detection_count: number;
  processing_time_ms: number;
  model_is_demo: boolean;
}

export interface InspectionListResponse {
  items: InspectionListItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface InspectionOut {
  id: string;
  created_at: string;
  updated_at: string;
  source_type: SourceType;
  original_filename: string;
  product_type: string;
  model_name: string;
  model_version: string;
  model_is_demo: boolean;
  decision: Decision;
  decision_reason: string;
  policy_version: string;
  status: string;
  processing_time_ms: number;
  image_width: number;
  image_height: number;
  frames_processed: number | null;
  notes: string | null;
  error_message: string | null;
  detections: DetectionOut[];
  original_image_url: string;
  annotated_image_url: string | null;
}

export interface ModelStatusOut {
  installed: boolean;
  is_demo: boolean;
  name: string | null;
  filename: string | null;
  path: string | null;
  format: string | null;
  task: string | null;
  version: string | null;
  device: string;
  backend: string;
  loaded: boolean;
  error: string | null;
  class_names: string[];
  train_imgsz?: number | null;
}

export interface CameraStatusOut {
  available: boolean;
  index: number;
  error: string | null;
}

export interface HealthOut {
  status: string;
  database: string;
  timestamp: string;
  version: string;
}

export interface SettingsOut {
  confidence_threshold: number;
  iou_threshold: number;
  image_size: number;
  reject_classes: string[];
  review_classes: string[];
  reject_min_confidence: number;
  product_type_default: string;
  max_upload_size_mb: number;
  data_retention_days: number;
}

export type SettingsUpdate = Partial<SettingsOut>;

export interface AnalyticsSummary {
  total_inspections: number;
  pass_count: number;
  review_count: number;
  reject_count: number;
  error_count: number;
  total_detections: number;
  defect_rate: number;
  avg_processing_time_ms: number;
  model_installed: boolean;
}

export interface DefectClassCount {
  class_name: string;
  count: number;
}

export interface AnalyticsDefects {
  by_class: DefectClassCount[];
}

export interface TrendPoint {
  date: string;
  total: number;
  pass_count: number;
  review_count: number;
  reject_count: number;
}

export interface AnalyticsTrends {
  points: TrendPoint[];
}

export interface ApiErrorBody {
  detail: string;
}
