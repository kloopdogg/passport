export interface User {
  id: string;
  email: string;
  display_name: string;
  role: 'admin' | 'manager' | 'architect';
  manager_id: string | null;
  is_active: boolean;
}

export interface Category {
  id: string;
  name: string;
  color_hex: string;
  created_at: string;
}

export interface Stamp {
  id: string;
  category_id: string;
  title: string;
  description: string;
  award_criteria: string;
  image_blob_path: string;
  is_active: boolean;
  created_at: string;
}

export interface StampPublic {
  id: string;
  title: string;
  description: string;
  image_blob_path: string;
  category: Category;
}

export interface Award {
  id: string;
  architect_id: string;
  stamp_id: string;
  stamp: Stamp;
  category: Category;
  awarded_by: string;
  verifier: string;
  notes: string | null;
  awarded_at: string;
}

export interface Passport {
  architect_id: string;
  active_stamp_count: number;
  tier: number;
  tier_name: string;
  next_tier: number | null;
  min_stamps_for_next_tier: number | null;
  awards: Award[];
}

export interface ArchitectSummary {
  id: string;
  display_name: string;
  active_stamp_count: number;
  tier: number;
  tier_name: string;
}
