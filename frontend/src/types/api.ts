export interface HealthResponse {
  status: "ok" | "degraded";
  database: "ok" | "unavailable";
}

export type RestaurantStatus = "PENDING_APPROVAL" | "ACTIVE" | "RESTRICTED" | "SUSPENDED" | "REJECTED";
export type Role = "OWNER" | "KITCHEN";

export interface Membership {
  restaurant_id: string;
  restaurant_name: string;
  restaurant_status: RestaurantStatus;
  role: Role;
}

export interface Me {
  id: string;
  phone: string;
  email: string | null;
  is_platform_admin: boolean;
  memberships: Membership[];
}

export interface RegistrationStatus {
  restaurant_id: string;
  name: string;
  status: RestaurantStatus;
  submitted_at: string;
  decided_at: string | null;
  rejection_reason: string;
  suspension_reason: string;
}

export interface StaffMember {
  id: string;
  phone: string;
  is_active: boolean;
  phone_verified: boolean;
}

export interface SupportRequestItem {
  id: string;
  category: string;
  subject: string;
  status: string;
  decision: string;
  decision_reason: string;
  created_at: string;
  decided_at: string | null;
}

export interface AdminRegistrationSummary {
  id: string;
  name: string;
  status: RestaurantStatus;
  submitted_at: string;
  decided_at: string | null;
  owner: { phone: string; email: string };
}

export interface AdminRegistrationDetail extends AdminRegistrationSummary {
  description: string;
  rejection_reason: string;
  suspension_reason: string;
  history: { from_status: string; to_status: string; reason: string; changed_at: string }[];
}

export interface AdminSupportItem {
  id: string;
  restaurant_id: string;
  restaurant_name: string;
  restaurant_status: RestaurantStatus;
  category: string;
  subject: string;
  body: string;
  status: string;
  decision: string;
  created_at: string;
}

export interface RestaurantProfile {
  id: string;
  name: string;
  description: string;
  status: RestaurantStatus;
}

export interface RestaurantSettings {
  enabled_modes: string[];
  accepts_orders: boolean;
  bill_request_enabled: boolean;
}

export interface MenuCategory {
  id: string;
  name: string;
  sort_order: number;
  is_active: boolean;
}

export interface ModifierOptionItem {
  id: string;
  name: string;
  extra_price: string;
  is_available: boolean;
  is_active: boolean;
}

export interface ModifierGroupItem {
  id: string;
  name: string;
  min_select: number;
  max_select: number;
  is_required: boolean;
  is_active: boolean;
  options: ModifierOptionItem[];
}

export interface MenuItemRecord {
  id: string;
  category_id: string;
  category_name: string;
  name: string;
  description: string;
  price: string;
  is_available: boolean;
  is_active: boolean;
  sort_order: number;
  modifier_groups: ModifierGroupItem[];
}

export interface TableRecord {
  id: string;
  number: string;
  is_active: boolean;
}

export interface QRInfo {
  token: string;
  path: string;
  created_at: string;
}
