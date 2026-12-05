// API Configuration
export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Confidence Levels
export const CONFIDENCE_LEVELS = [
  { label: 'Confirmed', value: 'confirmed', color: 'text-green-600 dark:text-green-400 bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800' },
  { label: 'Likely', value: 'likely', color: 'text-yellow-600 dark:text-yellow-400 bg-yellow-50 dark:bg-yellow-900/20 border-yellow-200 dark:border-yellow-800' },
  { label: 'Possible', value: 'possible', color: 'text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800' },
  { label: 'Unverified', value: 'unverified', color: 'text-gray-600 dark:text-gray-400 bg-gray-50 dark:bg-gray-900/20 border-gray-200 dark:border-gray-800' },
];

// Cleanup Actions
export const CLEANUP_ACTIONS = [
  { label: 'Request Deletion', value: 'request_deletion', icon: 'trash-2' },
  { label: 'Unsubscribe', value: 'unsubscribe', icon: 'log-out' },
  { label: 'Download Data', value: 'download_data', icon: 'download' },
  { label: 'Disable Ad Personalization', value: 'disable_ad_personalization', icon: 'barley-2' },
  { label: 'Manual Review', value: 'manual_review', icon: 'alert-circle' },
  { label: 'Mark as Ignored', value: 'mark_as_ignored', icon: 'minus-circle' },
  { label: 'Contact Support', value: 'contact_support', icon: 'mail' },
];

// Cleanup Statuses
export const CLEANUP_STATUSES = [
  { label: 'Not Started', value: 'not_started', color: 'text-gray-600 dark:text-gray-400 bg-gray-50 dark:bg-gray-900/20 border-gray-200 dark:border-gray-800' },
  { label: 'In Progress', value: 'in_progress', color: 'text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800' },
  { label: 'Completed', value: 'completed', color: 'text-green-600 dark:text-green-400 bg-green-50 dark:bg-green-900/20 border-green-200 dark:border-green-800' },
  { label: 'Failed', value: 'failed', color: 'text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-900/20 border-red-200 dark:border-red-800' },
  { label: 'Skipped', value: 'skipped', color: 'text-slate-600 dark:text-slate-400 bg-slate-50 dark:bg-slate-900/20 border-slate-200 dark:border-slate-800' },
];

// Account Statuses
export const ACCOUNT_STATUSES = [
  { label: 'Active', value: 'active', color: 'text-green-600 dark:text-green-400' },
  { label: 'Inactive', value: 'inactive', color: 'text-yellow-600 dark:text-yellow-400' },
  { label: 'Deleted', value: 'deleted', color: 'text-red-600 dark:text-red-400' },
  { label: 'Unknown', value: 'unknown', color: 'text-gray-600 dark:text-gray-400' },
];

// Categories
export const CATEGORIES = [
  { label: 'Social', value: 'social', icon: 'users' },
  { label: 'Shopping', value: 'shopping', icon: 'shopping-bag' },
  { label: 'News', value: 'news', icon: 'newspaper' },
  { label: 'Entertainment', value: 'entertainment', icon: 'film' },
  { label: 'Finance', value: 'finance', icon: 'credit-card' },
  { label: 'Travel', value: 'travel', icon: 'plane' },
  { label: 'Work', value: 'work', icon: 'briefcase' },
  { label: 'Health', value: 'health', icon: 'heart-pulse' },
  { label: 'Education', value: 'education', icon: 'book-open' },
  { label: 'Gaming', value: 'gaming', icon: 'gamepad' },
  { label: 'Other', value: 'other', icon: 'help-circle' },
];

// Spam Categories
export const SPAM_CATEGORIES = [
  { label: 'Loan Ads', value: 'loan_ads', icon: 'credit-card' },
  { label: 'Job Offers', value: 'job_offers', icon: 'briefcase' },
  { label: 'Promotions', value: 'promotions', icon: 'megaphone' },
  { label: 'Suspicious', value: 'suspicious', icon: 'alert-triangle' },
  { label: 'Marketing', value: 'marketing', icon: 'mail' },
  { label: 'Newsletter', value: 'newsletter', icon: 'mail-open' },
  { label: 'Transactional', value: 'transactional', icon: 'receipt' },
  { label: 'Other', value: 'other', icon: 'mail' },
];

// Scan Types
export const SCAN_TYPES = [
  { label: 'Full Scan', value: 'full_scan', description: 'Complete analysis of all emails' },
  { label: 'Quick Scan', value: 'quick_scan', description: 'Fast search for recent accounts' },
  { label: 'Service Scan', value: 'service_scan', description: 'Check specific service' },
];

// Scan Statuses
export const SCAN_STATUSES = [
  { label: 'Pending', value: 'pending', color: 'bg-gray-100 text-gray-800' },
  { label: 'Running', value: 'running', color: 'bg-blue-100 text-blue-800' },
  { label: 'Completed', value: 'completed', color: 'bg-green-100 text-green-800' },
  { label: 'Failed', value: 'failed', color: 'bg-red-100 text-red-800' },
  { label: 'Cancelled', value: 'cancelled', color: 'bg-slate-100 text-slate-800' },
];

// Local Storage Keys
export const STORAGE_KEYS = {
  THEME: 'detachme-theme',
  ACCESS_TOKEN: 'detachme-access-token',
  USER: 'detachme-user',
};

// Default Values
export const DEFAULT_PAGE_SIZE = 10;
export const DEFAULT_PAGINATION = { page: 1, limit: DEFAULT_PAGE_SIZE };

// File upload limits
export const MAX_FILE_SIZE = 10 * 1024 * 1024; // 10MB

// Date formats
export const DATE_FORMATS = {
  DISPLAY: 'MMM dd, yyyy',
  DATETIME: 'MMM dd, yyyy HH:mm',
  API: 'yyyy-MM-ddTHH:mm:ssZ',
};