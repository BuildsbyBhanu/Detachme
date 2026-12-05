'use client';
import { useState, useEffect, useCallback } from 'react';
import { useForm } from 'react-hook-form';
import { AxiosError } from 'axios';
import { useAuth } from '../../lib/auth-context';
import { PrivacySettings, GmailConnection } from '../../types';
import { privacyAPI, gmailAPI } from '../../lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Label } from '../../components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Switch } from '../../components/ui/switch';
import { Save, Moon, Sun, Database, AlertTriangle, MailCheck, Link2, Unlink, RefreshCw, Download } from 'lucide-react';

interface SettingsForm {
  data_retention_days: number;
  auto_cleanup_enabled: boolean;
  notifications_enabled: boolean;
  theme: 'light' | 'dark' | 'system';
}

const THEME_STORAGE_KEY = 'detachme-theme';

/** Extract the backend `detail` message from an Axios error, with a fallback. */
function errorDetail(err: unknown, fallback: string): string {
  if (err instanceof AxiosError) {
    const data = err.response?.data as { detail?: string } | undefined;
    return data?.detail || fallback;
  }
  return fallback;
}

function applyTheme(theme: string) {
  if (typeof document === 'undefined') return;
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
  const dark = theme === 'dark' || (theme === 'system' && prefersDark);
  document.documentElement.classList.toggle('dark', dark);
  localStorage.setItem(THEME_STORAGE_KEY, theme);
}

export default function SettingsPage() {
  const { user } = useAuth();
  const [settings, setSettings] = useState<PrivacySettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Gmail connection state
  const [connection, setConnection] = useState<GmailConnection | null>(null);
  const [gmailBusy, setGmailBusy] = useState(false);
  const [gmailMessage, setGmailMessage] = useState<string | null>(null);

  const { register, handleSubmit, watch, setValue } = useForm<SettingsForm>({
    defaultValues: {
      data_retention_days: 90,
      auto_cleanup_enabled: false,
      notifications_enabled: true,
      theme: 'system',
    }
  });

  const loadConnection = useCallback(async () => {
    try {
      const conn = await gmailAPI.getConnection();
      setConnection(conn);
    } catch {
      setConnection(null);
    }
  }, []);

  useEffect(() => {
    loadSettings();
    loadConnection();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Handle the Google OAuth redirect back to this page (redirect_uri = /settings):
  // Google appends ?code=...&state=..., or the server callback appends ?gmail=...
  useEffect(() => {
    if (typeof window === 'undefined') return;
    const params = new URLSearchParams(window.location.search);
    const code = params.get('code');
    const state = params.get('state');
    const statusParam = params.get('gmail');

    if (statusParam === 'connected') {
      setGmailMessage('Gmail account connected.');
      loadConnection();
      window.history.replaceState({}, '', window.location.pathname);
      return;
    }
    if (statusParam === 'error') {
      setGmailMessage(`Gmail connection failed: ${params.get('reason') || 'unknown error'}`);
      window.history.replaceState({}, '', window.location.pathname);
      return;
    }
    if (code) {
      // Basic CSRF check: the state we sent must be the state that came back.
      const expectedState = sessionStorage.getItem('detachme-oauth-state');
      if (expectedState && state && expectedState !== state) {
        setGmailMessage('Gmail connection failed: state mismatch. Please try again.');
      } else {
        completeGmailConnect(code);
      }
      window.history.replaceState({}, '', window.location.pathname);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const completeGmailConnect = async (code: string) => {
    setGmailBusy(true);
    setGmailMessage(null);
    try {
      const result = await gmailAPI.connect(code);
      setGmailMessage(result.message || 'Gmail account connected.');
      await loadConnection();
    } catch (err) {
      setGmailMessage(errorDetail(err, 'Failed to connect Gmail account.'));
    } finally {
      setGmailBusy(false);
      sessionStorage.removeItem('detachme-oauth-state');
    }
  };

  const loadSettings = async () => {
    try {
      setLoading(true);
      const data = await privacyAPI.getSettings();
      setSettings(data);
      setValue('data_retention_days', data.data_retention_days);
      setValue('auto_cleanup_enabled', data.auto_cleanup_enabled);
      setValue('notifications_enabled', data.notifications_enabled);
      setValue('theme', data.theme);
      // Apply the persisted theme immediately
      applyTheme(data.theme);
    } catch (error) {
      console.error('Failed to load settings', error);
      setError('Failed to load settings');
    } finally {
      setLoading(false);
    }
  };

  const onSubmit = async (data: SettingsForm) => {
    try {
      setSaving(true);
      setError(null);
      setSuccess(null);
      await privacyAPI.updateSettings(data);
      setSettings({ ...settings!, ...data, created_at: settings!.created_at, updated_at: new Date().toISOString() });
      applyTheme(data.theme);
      setSuccess('Settings saved.');
    } catch (err) {
      setError('Failed to save settings');
    } finally {
      setSaving(false);
    }
  };

  const handleConnectGmail = async () => {
    setGmailBusy(true);
    setGmailMessage(null);
    try {
      const { authUrl, state } = await gmailAPI.getConnectUrl();
      sessionStorage.setItem('detachme-oauth-state', state);
      window.location.href = authUrl;
    } catch (err) {
      setGmailMessage(errorDetail(err, 'Could not start the Gmail connection. Is OAuth configured on the server?'));
      setGmailBusy(false);
    }
  };

  const handleDisconnectGmail = async () => {
    if (!window.confirm('Disconnect your Gmail account? Stored tokens will be deleted.')) return;
    setGmailBusy(true);
    try {
      const result = await gmailAPI.disconnect();
      setGmailMessage(result.message || 'Gmail account disconnected.');
      setConnection(null);
    } catch (err) {
      setGmailMessage(errorDetail(err, 'Failed to disconnect Gmail account.'));
    } finally {
      setGmailBusy(false);
    }
  };

  const handleExportData = async () => {
    try {
      const data = await privacyAPI.exportData();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `detachme-data-export-${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      setError('Failed to export data');
    }
  };

  const handleDeleteAccount = async () => {
    if (!window.confirm('Are you sure you want to delete your account? This cannot be undone.')) return;
    try {
      // Step 1: request a short-lived confirmation code (issued to this session).
      await privacyAPI.requestDeletionCode();
      // Step 2: confirm with email + code.
      const email = prompt('Please enter your account email to confirm:');
      if (!email) return;
      const confirmationCode = prompt('Enter the confirmation code that was just issued to you:');
      if (!confirmationCode) return;
      if (!user) {
        setError('Could not verify your session. Please sign in again.');
        return;
      }
      await privacyAPI.deleteAccount({ email, userId: user.id, confirmationCode });
      alert('Your account and all associated data have been permanently deleted.');
      window.location.href = '/login';
    } catch (err) {
      setError(errorDetail(err, 'Failed to delete account'));
    }
  };

  if (loading) {
    return (
      <div className="container mx-auto p-6 max-w-6xl">
        <h1 className="text-3xl font-bold mb-6">Settings</h1>
        <div className="grid gap-6">
          {[...Array(4)].map((_, i) => (
            <Card key={i}>
              <CardContent className="p-6">
                <div className="h-6 bg-gray-200 rounded animate-pulse mb-4" />
                <div className="h-4 bg-gray-200 rounded animate-pulse mb-2" />
                <div className="h-8 bg-gray-200 rounded animate-pulse w-1/3" />
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto p-6 max-w-6xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Settings</h1>
        <p className="text-gray-600 mt-1">Manage your preferences and privacy settings</p>
      </div>

      {error && (
        <Card className="bg-red-50 border-red-200">
          <CardContent className="p-4">
            <p className="text-red-600">{error}</p>
          </CardContent>
        </Card>
      )}
      {success && (
        <Card className="bg-green-50 border-green-200">
          <CardContent className="p-4">
            <p className="text-green-700">{success}</p>
          </CardContent>
        </Card>
      )}

      {/* Gmail Connection */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <MailCheck className="h-5 w-5" />
            Gmail Connection
          </CardTitle>
          <CardDescription>
            Connect your Gmail account (read-only access) so DetachMe can scan for registered services
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {gmailMessage && (
            <p className={`text-sm ${gmailMessage.toLowerCase().includes('fail') || gmailMessage.toLowerCase().includes('could not') ? 'text-red-600' : 'text-green-700'}`}>
              {gmailMessage}
            </p>
          )}
          {connection ? (
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium">{connection.googleEmail}</p>
                <p className="text-sm text-muted-foreground">
                  Connected {new Date(connection.connectedAt).toLocaleString()}
                </p>
              </div>
              <div className="flex gap-2">
                <Button variant="outline" onClick={() => gmailAPI.refresh().then(() => setGmailMessage('Access token refreshed.'))} disabled={gmailBusy}>
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Refresh Token
                </Button>
                <Button variant="outline" className="border-red-300 text-red-700 hover:bg-red-100" onClick={handleDisconnectGmail} disabled={gmailBusy}>
                  <Unlink className="h-4 w-4 mr-2" />
                  Disconnect
                </Button>
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">
                No Gmail account connected. DetachMe requests <strong>read-only</strong> access
                (gmail.readonly) and never reads email bodies.
              </p>
              <Button onClick={handleConnectGmail} disabled={gmailBusy}>
                {gmailBusy ? <RefreshCw className="h-4 w-4 mr-2 animate-spin" /> : <Link2 className="h-4 w-4 mr-2" />}
                Connect Gmail
              </Button>
            </div>
          )}
        </CardContent>
      </Card>

      <form onSubmit={handleSubmit(onSubmit)}>
        <div className="grid gap-6">
          {/* Privacy Settings */}
          <Card>
            <CardHeader>
              <CardTitle>Privacy Settings</CardTitle>
              <CardDescription>Control your data sharing and retention preferences</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div>
                <Label className="text-sm font-medium mb-2 block">
                  Data Retention Period
                </Label>
                <div className="flex items-center gap-4">
                  <Input
                    type="number"
                    {...register('data_retention_days', { valueAsNumber: true })}
                    className="w-24"
                    min={1}
                    max={3650}
                  />
                  <span className="text-sm text-muted-foreground">days</span>
                </div>
                <p className="text-xs text-muted-foreground mt-1">
                  How long to keep your scan data before automatic deletion
                </p>
              </div>

              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="auto_cleanup">
                    Auto Cleanup
                  </Label>
                  <p className="text-sm text-muted-foreground">
                    Automatically mark low-confidence accounts for cleanup
                  </p>
                </div>
                <Switch
                  id="auto_cleanup"
                  checked={watch('auto_cleanup_enabled')}
                  onCheckedChange={(checked) => setValue('auto_cleanup_enabled', checked)}
                />
              </div>
            </CardContent>
          </Card>

          {/* Notifications */}
          <Card>
            <CardHeader>
              <CardTitle>Notifications</CardTitle>
              <CardDescription>Control how and when you receive notifications</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="notifications">
                    Enable Notifications
                  </Label>
                  <p className="text-sm text-muted-foreground">
                    Receive alerts about new accounts and cleanup opportunities
                  </p>
                </div>
                <Switch
                  id="notifications"
                  checked={watch('notifications_enabled')}
                  onCheckedChange={(checked) => setValue('notifications_enabled', checked)}
                />
              </div>
            </CardContent>
          </Card>

          {/* Appearance */}
          <Card>
            <CardHeader>
              <CardTitle>Appearance</CardTitle>
              <CardDescription>Customize your visual experience</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div className="space-y-0.5">
                  <Label htmlFor="theme">
                    Theme
                  </Label>
                  <p className="text-sm text-muted-foreground">
                    Choose your preferred color scheme
                  </p>
                </div>
                <Select
                  value={watch('theme')}
                  onValueChange={(value) => {
                    setValue('theme', value as SettingsForm['theme']);
                    applyTheme(value);
                  }}
                >
                  <SelectTrigger className="w-[180px]">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="light">
                      <Sun className="h-4 w-4 mr-2 inline" />
                      Light
                    </SelectItem>
                    <SelectItem value="dark">
                      <Moon className="h-4 w-4 mr-2 inline" />
                      Dark
                    </SelectItem>
                    <SelectItem value="system">
                      <Database className="h-4 w-4 mr-2 inline" />
                      System
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>

          {/* Danger Zone */}
          <Card className="border-red-200">
            <CardHeader>
              <CardTitle className="text-red-600 flex items-center gap-2">
                <AlertTriangle className="h-5 w-5" />
                Danger Zone
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="p-4 bg-red-50 border border-red-100 rounded-lg">
                <p className="text-sm text-red-700 mb-4">
                  These actions are irreversible. Use with caution.
                </p>

                <div className="flex gap-3">
                  <Button
                    type="button"
                    variant="outline"
                    className="border-red-300 text-red-700 hover:bg-red-100"
                    onClick={handleExportData}
                  >
                    <Download className="h-4 w-4 mr-2" />
                    Export Data
                  </Button>
                  <Button
                    type="button"
                    variant="outline"
                    className="border-red-300 text-red-700 hover:bg-red-100"
                    onClick={handleDeleteAccount}
                  >
                    Delete Account
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Save Button */}
          <div className="flex justify-end">
            <Button type="submit" disabled={saving}>
              <Save className="h-4 w-4 mr-2" />
              {saving ? 'Saving...' : 'Save Settings'}
            </Button>
          </div>
        </div>
      </form>
    </div>
  );
}
