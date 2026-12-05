// User types
export interface User {
  id: string;
  email: string;
  createdAt: string;
}

export interface AuthResponse {
  user: User;
  accessToken: string;
  tokenType: string;
}

// Gmail Connection types
export interface GmailConnection {
  id: string;
  googleEmail: string;
  connectedAt: string;
  lastUsedAt: string | null;
}

export interface GmailConnectResponse {
  authUrl: string;
  state: string;
}

export interface GmailDisconnectResponse {
  success: boolean;
  message: string;
}

// Scan types
export type ScanStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';
export type ScanType = 'full_scan' | 'quick_scan' | 'service_scan';

export interface ScanResults {
  totalAccounts: number;
  discoveredAccounts: number;
  emailSenders: number;
  servicesFound: number;
  recommendations: string[];
  // Real execution progress (populated by the backend scan pipeline)
  progress?: number;
  phase?: string;
  processedMessages?: number;
  totalMessages?: number;
}

export interface Scan {
  id: string;
  scanType: ScanType;
  status: ScanStatus;
  startedAt: string | null;
  completedAt: string | null;
  errorMessage: string | null;
  results: ScanResults;
}

// Service types
export type Category = 
  | 'social'
  | 'shopping'
  | 'news'
  | 'entertainment'
  | 'finance'
  | 'travel'
  | 'work'
  | 'health'
  | 'education'
  | 'gaming'
  | 'other';

export interface Service {
  id: string;
  name: string;
  domain: string;
  alternativeDomains: string[] | null;
  category: Category;
  officialUrl: string | null;
  deletionUrl: string | null;
  privacyUrl: string | null;
  unsubscribeUrl: string | null;
}

export type AccountStatus = 'active' | 'inactive' | 'deleted' | 'unknown';
export type ConfidenceLevel = 'confirmed' | 'likely' | 'possible' | 'unverified';
export type EvidenceType = 
  | 'email_confirmation'
  | 'profile_picture'
  | 'username_match'
  | 'domain_correlation'
  | 'recovery_email'
  | 'phone_match';
export type CleanupStatus = 'not_started' | 'in_progress' | 'completed' | 'failed' | 'skipped';

// Discovered Account types
export interface DiscoveredAccount {
  id: string;
  serviceId: string | null;
  email: string;
  domain: string | null;
  category: Category | null;
  confidence: number;
  evidenceType: EvidenceType | null;
  accountStatus: AccountStatus;
  cleanupStatus: CleanupStatus;
  detectedAt: string;
  service: Service | null;
}

// Email Sender types (for spam intelligence)
export type SpamCategory = 
  | 'loan_ads'
  | 'job_offers'
  | 'promotions'
  | 'suspicious'
  | 'marketing'
  | 'newsletter'
  | 'transactional'
  | 'other';

export interface EmailSender {
  id: string;
  senderEmail: string;
  senderDomain: string | null;
  displayName: string | null;
  category: SpamCategory | null;
  classificationConfidence: number;
  firstDetectedAt: string;
  lastDetectedAt: string;
  messageCount: number;
}

// Cleanup Activity types
export type CleanupAction = 
  | 'request_deletion'
  | 'unsubscribe'
  | 'download_data'
  | 'disable_ad_personalization'
  | 'manual_review'
  | 'mark_as_ignored'
  | 'contact_support';

export interface CleanupActivity {
  id: string;
  discoveredAccountId: string;
  action: CleanupAction;
  status: CleanupStatus;
  notes: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface CreateCleanupActivityResult {
  success: boolean;
  activityId: string;
}

// Dashboard types
export interface DashboardStats {
  totalAccounts: number;
  totalSenders: number;
  pendingCleanup: number;
  confidenceBreakdown: {
    confirmed: number;
    likely: number;
    possible: number;
    unverified: number;
  };
  recentActivity: Array<{
    timestamp: string;
    description: string;
  }>;
}

export interface SpamTrend {
  month: string;
  senders: number;
}

export interface SpamCategoryBreakdown {
  category: string;
  count: number;
  percentage: number;
}

// Settings types
export interface PrivacySettings {
  data_retention_days: number;
  auto_cleanup_enabled: boolean;
  notifications_enabled: boolean;
  theme: 'light' | 'dark' | 'system';
  encrypt_local_data: boolean;
  created_at?: string;
  updated_at?: string;
}

export interface GmailSettings {
  connected: boolean;
  email: string | null;
  connectedAt: string | null;
}

export interface AccountDeletionRequest {
  email: string;
  userId: string;
  confirmationCode: string;
}

// Form types
export interface ConnectGmailFormValues {
  email: string;
}

export interface CleanupFormValues {
  notes: string;
  action: CleanupAction;
}

export interface SettingsFormValues {
  dataRetentionDays: number;
  autoDeleteData: boolean;
}

// Pagination types
export interface PaginationParams {
  page?: number;
  limit?: number;
  search?: string;
  sortBy?: string;
  sortOrder?: 'asc' | 'desc';
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  totalPages: number;
}

// Response types
export interface ApiResponse<T> {
  data: T;
  message?: string;
}

export interface ErrorResponse {
  message: string;
  details?: Record<string, unknown>;
}