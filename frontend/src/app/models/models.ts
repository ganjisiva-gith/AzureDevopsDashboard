export type PriorityBucket = 'high' | 'medium' | 'low' | 'unspecified';
export type RiskLevel = 'high' | 'medium' | 'low';

export interface WorkItem {
  id: number;
  title: string;
  type: string;
  state: string;
  assignee: string;
  iteration_path: string;
  area_path: string;
  tags: string[];
  parent_id: number | null;
  priority: number | null;
  priority_bucket: PriorityBucket;
  estimated_hours: number;
  completed_hours: number;
  remaining_hours: number;
  effort_points: number | null;
  percent_complete: number;
  url: string;
  children: WorkItem[];
  risk_level: RiskLevel;
  risk_score: number;
  risk_reasons: string[];
}

export interface BucketTotals {
  count: number;
  estimated_hours: number;
  completed_hours: number;
  remaining_hours: number;
  percent_complete: number;
  at_risk_count: number;
}

export interface Summary extends BucketTotals {
  by_priority: Record<PriorityBucket, BucketTotals>;
}

export interface PriorityReport {
  summary: Summary;
  priorities: Record<PriorityBucket, WorkItem[]>;
  cached: boolean;
  fetched_at?: number;
  error?: string;
  detail?: string;
}

export interface ConfigStatus {
  configured: boolean;
  organization: string | null;
  project: string | null;
  work_item_types: string[];
}
