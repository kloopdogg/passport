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

export interface TierInfo {
  tier: number;
  name: string;
  min_stamps: number;
  next_tier: TierInfo | null;
}

export interface CategoryInStamp {
  id: string;
  name: string;
  color_hex: string;
}

export interface StampInPassport {
  id: string;
  title: string;
  description: string;
  image_blob_path: string;
  color_hex_override: string | null;
  category: CategoryInStamp;
}

export interface AwardInPassport {
  id: string;
  stamp: StampInPassport;
  verifier: string;
  notes: string | null;
  awarded_at: string;
  awarded_by: string;
}

export interface PassportData {
  architect: User;
  active_stamp_count: number;
  tier: TierInfo;
  awards: AwardInPassport[];
}

export interface ArchitectSummary {
  id: string;
  display_name: string;
  email: string;
  active_stamp_count: number;
  tier: TierInfo;
}
