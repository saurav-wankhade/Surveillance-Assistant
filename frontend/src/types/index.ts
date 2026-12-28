export interface Video {
  id: string;
  filename: string;
  duration_seconds: number;
  video_summary: string;
  processing_status: "completed" | "processing" | "failed";
  created_at: string;
}

export interface Observation {
  id: string;
  timestamp_seconds: number;
  timestamp: string;
  scene_number: number;
  description: string;
  entities: string[];
  evidence_type: "direct_observation" | "inference";
}


export interface Event {
  id: string;
  start_seconds: number;
  end_seconds: number;
  scene_number: number;
  category: string;
  description: string;
  entities: string[];
  concern_level: "none" | "low" | "moderate" | "high";
}


export interface ConcernDistribution {
  none: number;
  low: number;
  moderate: number;
  high: number;
}

export interface CategoryDistribution {
  category: string;
  count: number;
}

export interface DashboardStatistics {
  total_scenes: number;
  total_observations: number;
  total_events: number;
  concern_distribution: ConcernDistribution;
  category_distribution: CategoryDistribution[];
}

export interface DashboardResponse {
  video: Video;
  statistics: DashboardStatistics;
}
