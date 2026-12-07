export interface User {
  id: number;
  full_name: string;
  email: string;
  role: "organizer" | "admin" | "staff" | "coordinator";
  organization?: string | null;
  phone?: string | null;
  is_active: boolean;
  created_at?: string;
}

export interface Venue {
  id: number;
  venue_code: string;
  name: string;
  venue_type: string;
  address: string;
  capacity: number;
  description: string;
  availability_status: string;
  facilities: string[];
  facilities_text: string;
  created_at?: string;
}

export interface Resource {
  id: number;
  resource_code: string;
  name: string;
  resource_type: string;
  total_quantity: number;
  available_quantity: number;
  allocated_quantity: number;
  status: string;
  description: string;
  created_at?: string;
}

export interface ResourceAllocation {
  id: number;
  event_id: number;
  event_name?: string;
  event_date?: string;
  start_time?: string;
  end_time?: string;
  resource_id: number;
  resource_code?: string;
  resource_name?: string;
  resource_type?: string;
  quantity_allocated: number;
  status: string;
  notes?: string;
  allocated_at?: string;
  released_at?: string;
}

export interface EventItem {
  id: number;
  event_code: string;
  name: string;
  description: string;
  category: string;
  event_date: string;
  start_time: string;
  end_time: string;
  venue_id: number;
  venue_name?: string;
  venue_capacity?: number;
  expected_attendees: number;
  max_capacity: number;
  status: string;
  budget: number;
  created_by?: number;
  organizer_name?: string;
  created_at?: string;
  venue?: Venue;
  resource_allocations?: ResourceAllocation[];
}

export interface Registration {
  id: number;
  attendee_id: number;
  event_id: number;
  event_name?: string;
  event_code?: string;
  event_date?: string;
  full_name: string;
  email: string;
  phone: string;
  organization?: string;
  category: string;
  status: string;
  ticket_code?: string;
  ticket_status?: string;
  checked_in: boolean;
  checked_in_at?: string | null;
  registered_at?: string;
  cancelled_at?: string | null;
}

export interface TicketInfo {
  id: number;
  ticket_code: string;
  registration_id: number;
  event_id: number;
  event_name?: string;
  event_code?: string;
  event_date?: string;
  start_time?: string;
  end_time?: string;
  venue_name?: string;
  venue_address?: string;
  attendee_id: number;
  attendee_name?: string;
  attendee_email?: string;
  attendee_phone?: string;
  attendee_category?: string;
  registration_status?: string;
  status: string;
  checked_in: boolean;
  checked_in_at?: string | null;
  qr_payload: string;
  qr_code_data_uri?: string;
  issued_at?: string;
}

export interface AttendanceSummary {
  total_registered: number;
  total_present: number;
  total_absent: number;
  total_cancelled: number;
  attendance_percentage: number;
}

export interface AttendanceRecord {
  id: number;
  ticket_code: string;
  event_id: number;
  event_name?: string;
  attendee_name?: string;
  attendee_email?: string;
  category?: string;
  check_in_status: string;
  verification_method: string;
  checked_in_at: string;
}

export interface Vendor {
  id: number;
  vendor_code: string;
  vendor_name: string;
  company_name: string;
  contact_person: string;
  email: string;
  phone: string;
  address: string;
  service_category: string;
  approval_status: string;
  contract_status: string;
  contract_start_date?: string | null;
  contract_end_date?: string | null;
  payment_terms?: string;
  notes?: string;
}

export interface VendorAssignment {
  id: number;
  vendor_id: number;
  vendor_code?: string;
  vendor_name?: string;
  company_name?: string;
  service_category?: string;
  event_id: number;
  event_name?: string;
  event_date?: string;
  service_description: string;
  assignment_status: string;
  agreed_amount: number;
  communication_log?: string;
  assigned_at?: string;
}

export interface BudgetItem {
  id: number;
  event_id: number;
  event_name?: string;
  event_code?: string;
  event_date?: string;
  total_allocated_budget: number;
  total_expenses: number;
  pending_expenses: number;
  remaining_balance: number;
  utilization_percentage: number;
  notes?: string;
}

export interface ExpenseItem {
  id: number;
  expense_code: string;
  event_id: number;
  event_name?: string;
  title: string;
  category: string;
  amount: number;
  expense_date: string;
  vendor_id?: number | null;
  vendor_name?: string | null;
  description: string;
  status: string;
  latest_comment?: string;
  decided_at?: string | null;
}

export interface ApprovalRecord {
  id: number;
  expense_id: number;
  expense_code?: string;
  expense_title?: string;
  amount: number;
  event_name?: string;
  decision: string;
  comments: string;
  decider_name?: string;
  decided_at?: string;
}

export interface SponsorItem {
  id: number;
  sponsor_code: string;
  sponsor_name: string;
  company: string;
  contact_info: string;
  email?: string;
  phone?: string;
  sponsorship_amount: number;
  sponsorship_category: string;
  event_id: number;
  event_name?: string;
  payment_status: string;
  notes?: string;
}

export interface NotificationItem {
  id: number;
  user_id?: number | null;
  event_id?: number | null;
  notification_type: string;
  title: string;
  message: string;
  channel: string;
  delivery_status: string;
  is_read: boolean;
  created_at: string;
}

