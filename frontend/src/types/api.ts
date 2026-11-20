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
  occupied: boolean;
  cleaned_at: string | null;
  qr_token: string | null;
}

export interface QRInfo {
  token: string;
  path: string;
  created_at: string;
}

export interface PublicOption {
  id: string;
  name: string;
  extra_price: string;
  is_available: boolean;
}

export interface PublicModifierGroup {
  id: string;
  name: string;
  min_select: number;
  max_select: number;
  is_required: boolean;
  options: PublicOption[];
}

export interface PublicItem {
  id: string;
  name: string;
  description: string;
  price: string;
  is_available: boolean;
  modifier_groups: PublicModifierGroup[];
}

export interface PublicCategory {
  id: string;
  name: string;
  items: PublicItem[];
}

export interface PublicBranding {
  logo_url?: string | null;
  background_image_url?: string | null;
  frame_background: string;
  frame_text: string;
  header_text: string;
  footer_text: string;
  platform_footer: string;
  template: "CLASSIC" | "MODERN";
  dark_mode: "LIGHT" | "DARK" | "SYSTEM";
  price_style: "FULL" | "SHORT";
  primary: string;
  primary_text: string;
  title: string;
  subtitle: string;
  category: string;
  background: string;
}

export interface PublicMenu {
  restaurant: {
    branding: PublicBranding;
    name: string;
    description: string;
    enabled_modes: string[];
    bill_request_enabled: boolean;
    accepting_orders: boolean;
  };
  categories: PublicCategory[];
}

export interface CartIssue {
  menu_item_id: string;
  code: string;
  message: string;
}

export interface CartValidation {
  accepting_orders: boolean;
  subtotal: string;
  total: string;
  lines: { menu_item_id: string; name: string; quantity: number; unit_price: string; line_total: string; options: string[] }[];
}

export interface OrderStatusView {
  order_id: string;
  display_number: number;
  status: "RECEIVED" | "PREPARING" | "READY" | "COMPLETED" | "REJECTED";
  mode: string;
  total: string;
  restaurant_name: string;
  created_at: string;
  items: { name: string; quantity: number; line_total: string; options: string[] }[];
}

export interface SessionOrder {
  order_id: string;
  display_number: number;
  status: "RECEIVED" | "PREPARING" | "READY" | "COMPLETED" | "REJECTED";
  total: string;
  created_at: string;
  items: { name: string; quantity: number; line_total: string; options: string[] }[];
}

export interface SessionView {
  mode: "dine_in" | "self_service";
  table_number: string | null;
  expires_at: string;
  running_total: string;
  orders: SessionOrder[];
  restored?: boolean;
  bill_request_enabled: boolean;
  bill_request_status: "PENDING" | "PROCESSING" | null;
  bill: BillView | null;
}

export interface OwnerSessionSummary {
  id: string;
  table_number: string | null;
  status: string;
  opened_at: string;
  expires_at: string;
  order_count: number;
  running_total: string;
}

export interface BillPayment {
  amount: string;
  method: "CASH" | "CARD" | "UPI_COUNTER";
  recorded_at: string;
}

export interface BillView {
  id: string;
  status: "ISSUED" | "PAID" | "VOID";
  total: string;
  paid: string;
  balance: string;
  issued_at: string;
  payments: BillPayment[];
}
