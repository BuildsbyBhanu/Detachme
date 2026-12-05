'use client';

import axios, { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios';
import { API_BASE_URL } from './constants';
import {
  User,
  AuthResponse,
  GmailConnection,
  GmailConnectResponse,
  GmailDisconnectResponse,
  Scan,
  ScanResults,
  DiscoveredAccount,
  EmailSender,
  Service,
  CleanupActivity,
  DashboardStats,
  SpamTrend,
  SpamCategoryBreakdown,
  PrivacySettings,
  AccountDeletionRequest,
  PaginationParams,
  PaginatedResponse,
  ApiResponse,
} from '../types';

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true,
});

// Token storage helpers
const getToken = (): string | null => {
  if (typeof window === 'undefined') return null;
  return localStorage.getItem('detachme-access-token');
};

const setToken = (token: string): void => {
  if (typeof window === 'undefined') return;
  localStorage.setItem('detachme-access-token', token);
};

const removeToken = (): void => {
  if (typeof window === 'undefined') return;
  localStorage.removeItem('detachme-access-token');
};

// Request interceptor to add auth token
api.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = getToken();
    if (token && config.headers) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error: AxiosError) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    if (
      error.response?.status === 401 &&
      typeof window !== 'undefined' &&
      // Don't hijack auth endpoints (failed login/register) or we'd loop on /login
      !error.config?.url?.includes('/api/v1/auth/') &&
      window.location.pathname !== '/login'
    ) {
      removeToken();
      const callbackUrl = encodeURIComponent(window.location.pathname);
      window.location.href = `/login?callbackUrl=${callbackUrl}`;
    }
    return Promise.reject(error);
  }
);

// Auth APIs
export const authAPI = {
  login: async (email: string, password: string): Promise<AuthResponse> => {
    const response = await api.post<ApiResponse<AuthResponse>>('/api/v1/auth/login', {
      email,
      password,
    });
    return response.data.data;
  },

  register: async (email: string, password: string): Promise<AuthResponse> => {
    const response = await api.post<ApiResponse<AuthResponse>>('/api/v1/auth/register', {
      email,
      password,
    });
    return response.data.data;
  },

  getMe: async (): Promise<User> => {
    const response = await api.get<ApiResponse<User>>('/api/v1/auth/me');
    return response.data.data;
  },

  logout: async (): Promise<void> => {
    await api.post('/api/v1/auth/logout');
    removeToken();
  },
};

// Gmail Connection APIs
export const gmailAPI = {
  getConnectUrl: async (): Promise<GmailConnectResponse> => {
    const response = await api.get<ApiResponse<GmailConnectResponse>>('/api/v1/auth/gmail/url');
    return response.data.data;
  },

  connect: async (authCode: string): Promise<{ connected: boolean; message: string }> => {
    const response = await api.post<ApiResponse<{ connected: boolean; message: string }>>('/api/v1/gmail/connect', {
      code: authCode,
    });
    return response.data.data;
  },

  disconnect: async (): Promise<GmailDisconnectResponse> => {
    const response = await api.delete<ApiResponse<GmailDisconnectResponse>>('/api/v1/gmail/disconnect');
    return response.data.data;
  },

  getConnection: async (): Promise<GmailConnection | null> => {
    try {
      const response = await api.get<ApiResponse<GmailConnection>>('/api/v1/gmail/connection');
      return response.data.data;
    } catch (error) {
      if ((error as AxiosError).response?.status === 404) {
        return null;
      }
      throw error;
    }
  },

  refresh: async (): Promise<{ success: boolean; message: string }> => {
    const response = await api.post<ApiResponse<{ success: boolean; message: string }>>('/api/v1/gmail/refresh');
    return response.data.data;
  },
};

// Scan APIs
export const scanAPI = {
  list: async (params?: PaginationParams): Promise<PaginatedResponse<Scan>> => {
    const response = await api.get<ApiResponse<PaginatedResponse<Scan>>>('/api/v1/scans', {
      params,
    });
    return response.data.data;
  },

  create: async (scanType: string = 'full_scan'): Promise<Scan> => {
    const response = await api.post<ApiResponse<Scan>>('/api/v1/scans', {
      scanType,
    });
    return response.data.data;
  },

  get: async (scanId: string): Promise<Scan> => {
    const response = await api.get<ApiResponse<Scan>>(`/api/v1/scans/${scanId}`);
    return response.data.data;
  },

  delete: async (scanId: string): Promise<void> => {
    await api.delete(`/api/v1/scans/${scanId}`);
  },

  getResults: async (scanId: string): Promise<ScanResults> => {
    const response = await api.get<ApiResponse<ScanResults>>(`/api/v1/scans/${scanId}/results`);
    return response.data.data;
  },

  getDiscoveredAccounts: async (scanId: string): Promise<DiscoveredAccount[]> => {
    const response = await api.get<ApiResponse<DiscoveredAccount[]>>(`/api/v1/scans/${scanId}/accounts`);
    return response.data.data;
  },

  getEmailSenders: async (scanId: string): Promise<EmailSender[]> => {
    const response = await api.get<ApiResponse<EmailSender[]>>(`/api/v1/scans/${scanId}/senders`);
    return response.data.data;
  },
};

// Account APIs
export const accountAPI = {
  list: async (params?: PaginationParams): Promise<PaginatedResponse<DiscoveredAccount>> => {
    const response = await api.get<ApiResponse<PaginatedResponse<DiscoveredAccount>>>('/api/v1/accounts', {
      params,
    });
    return response.data.data;
  },

  get: async (accountId: string): Promise<DiscoveredAccount> => {
    const response = await api.get<ApiResponse<DiscoveredAccount>>(`/api/v1/accounts/${accountId}`);
    return response.data.data;
  },

  delete: async (accountId: string): Promise<void> => {
    await api.delete(`/api/v1/accounts/${accountId}`);
  },

  getServices: async (): Promise<Service[]> => {
    const response = await api.get<ApiResponse<Service[]>>('/api/v1/services');
    return response.data.data;
  },

  getByService: async (serviceId: string): Promise<DiscoveredAccount[]> => {
    const response = await api.get<ApiResponse<DiscoveredAccount[]>>(`/api/v1/services/${serviceId}/accounts`);
    return response.data.data;
  },
};

// Spam/Sender APIs
export const spamAPI = {
  listSenders: async (params?: PaginationParams): Promise<PaginatedResponse<EmailSender>> => {
    const response = await api.get<ApiResponse<PaginatedResponse<EmailSender>>>('/api/v1/spam/senders', {
      params,
    });
    return response.data.data;
  },

  getSender: async (senderId: string): Promise<EmailSender> => {
    const response = await api.get<ApiResponse<EmailSender>>(`/api/v1/spam/senders/${senderId}`);
    return response.data.data;
  },

  getCategories: async (): Promise<SpamCategoryBreakdown[]> => {
    const response = await api.get<ApiResponse<SpamCategoryBreakdown[]>>('/api/v1/spam/categories');
    return response.data.data;
  },

  getTrends: async (months: number = 6): Promise<SpamTrend[]> => {
    const response = await api.get<ApiResponse<SpamTrend[]>>('/api/v1/spam/trends', {
      params: { months },
    });
    return response.data.data;
  },

  getTopSenders: async (limit: number = 10): Promise<EmailSender[]> => {
    const response = await api.get<ApiResponse<EmailSender[]>>('/api/v1/spam/top-senders', {
      params: { limit },
    });
    return response.data.data;
  },
};

// Cleanup APIs
export const cleanupAPI = {
  listActivities: async (params?: PaginationParams): Promise<PaginatedResponse<CleanupActivity>> => {
    const response = await api.get<ApiResponse<PaginatedResponse<CleanupActivity>>>('/api/v1/cleanup/activities', {
      params,
    });
    return response.data.data;
  },

  createActivity: async (data: {
    discoveredAccountId: string;
    action: string;
    notes?: string;
  }): Promise<CleanupActivity> => {
    const response = await api.post<ApiResponse<CleanupActivity>>('/api/v1/cleanup/activities', data);
    return response.data.data;
  },

  getActivity: async (activityId: string): Promise<CleanupActivity> => {
    const response = await api.get<ApiResponse<CleanupActivity>>(`/api/v1/cleanup/activities/${activityId}`);
    return response.data.data;
  },

  updateActivity: async (activityId: string, data: {
    status?: string;
    notes?: string;
  }): Promise<CleanupActivity> => {
    const response = await api.patch<ApiResponse<CleanupActivity>>(`/api/v1/cleanup/activities/${activityId}`, data);
    return response.data.data;
  },

  deleteActivity: async (activityId: string): Promise<void> => {
    await api.delete(`/api/v1/cleanup/activities/${activityId}`);
  },
};

// Dashboard APIs
export const dashboardAPI = {
  getStats: async (): Promise<DashboardStats> => {
    const response = await api.get<ApiResponse<DashboardStats>>('/api/v1/dashboard/stats');
    return response.data.data;
  },

  getRecentActivity: async (limit: number = 10): Promise<DashboardStats['recentActivity']> => {
    const response = await api.get<ApiResponse<DashboardStats['recentActivity']>>('/api/v1/dashboard/recent-activity', {
      params: { limit },
    });
    return response.data.data;
  },
};

// Privacy/Settings APIs
export const privacyAPI = {
  getSettings: async (): Promise<PrivacySettings> => {
    const response = await api.get<ApiResponse<PrivacySettings>>('/api/v1/privacy/settings');
    return response.data.data;
  },

  updateSettings: async (settings: Partial<PrivacySettings>): Promise<PrivacySettings> => {
    const response = await api.put<ApiResponse<PrivacySettings>>('/api/v1/privacy/settings', settings);
    return response.data.data;
  },

  deleteAccount: async (request: AccountDeletionRequest): Promise<{ success: boolean; message: string }> => {
    const response = await api.post<ApiResponse<{ success: boolean; message: string }>>('/api/v1/privacy/delete-account', request);
    return response.data.data;
  },

  requestDeletionCode: async (): Promise<{ message: string; expiresInMinutes: number }> => {
    const response = await api.post<ApiResponse<{ message: string; expiresInMinutes: number }>>('/api/v1/privacy/delete-account/request-code');
    return response.data.data;
  },

  exportData: async (): Promise<Record<string, unknown>> => {
    const response = await api.get<ApiResponse<Record<string, unknown>>>('/api/v1/privacy/export');
    return response.data.data;
  },
};

// Export the axios instance for custom requests
export { api };

// Export token utilities
export { getToken, setToken, removeToken };