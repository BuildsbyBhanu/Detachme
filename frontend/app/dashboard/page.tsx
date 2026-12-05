'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { isAxiosError } from 'axios';
import { DashboardStats, DiscoveredAccount, CleanupActivity, Scan } from '../../types';
import { dashboardAPI, accountAPI, cleanupAPI } from '../../lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Progress } from '../../components/ui/progress';
import { ACCOUNT_STATUSES, CLEANUP_STATUSES, CLEANUP_ACTIONS, CONFIDENCE_LEVELS } from '../../lib/constants';
import { Badge } from '../../components/ui/badge';
import { CheckCircle, Clock, AlertCircle, TrendingUp, UserPlus, Shield } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

export default function DashboardPage() {
  const router = useRouter();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        setLoading(true);
        const data = await dashboardAPI.getStats();
        setStats(data);
      } catch (err) {
        // If unauthorized, redirect to login
        if (isAxiosError(err) && err.response?.status === 401) {
          const callbackUrl = encodeURIComponent('/dashboard');
          router.replace(`/login?callbackUrl=${callbackUrl}`);
          return;
        }
        setError('Failed to load dashboard data');
      } finally {
        setLoading(false);
      }
    };
    loadDashboard();
  }, [router]);

  const getConfidenceColor = (level: string) => {
    const levelConfig = CONFIDENCE_LEVELS.find(l => l.value === level);
    return levelConfig?.color || 'text-gray-600';
  };

  const getStatusColor = (status: string) => {
    const statusConfig = CLEANUP_STATUSES.find(s => s.value === status);
    return statusConfig?.color || 'bg-gray-100 text-gray-800';
  };

  if (loading) {
    return (
      <div className="container mx-auto p-6 max-w-6xl">
        <h1 className="text-3xl font-bold mb-6">Dashboard</h1>
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          {[...Array(4)].map((_, i) => (
            <Card key={i}>
              <CardContent className="p-6">
                <div className="h-8 bg-gray-200 rounded animate-pulse mb-2" />
                <div className="h-6 bg-gray-200 rounded animate-pulse" />
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="container mx-auto p-6 max-w-6xl">
        <h1 className="text-3xl font-bold mb-6">Dashboard</h1>
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-red-600">{error}</p>
        </div>
      </div>
    );
  }

  if (!stats) {
    return (
      <div className="container mx-auto p-6 max-w-6xl">
        <h1 className="text-3xl font-bold mb-6">Dashboard</h1>
        <p className="text-gray-600">No data available</p>
      </div>
    );
  }

  return (
    <div className="container mx-auto p-6 max-w-6xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Dashboard</h1>
        <p className="text-gray-600 mt-1">Overview of your digital footprint</p>
      </div>

      {/* Quick Stats */}
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Total Accounts</CardTitle>
            <UserPlus className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <CardTitle className="text-2xl font-bold">{stats.totalAccounts}</CardTitle>
            <CardDescription>Accounts discovered in your scans</CardDescription>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Email Senders</CardTitle>
            <AlertCircle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <CardTitle className="text-2xl font-bold">{stats.totalSenders}</CardTitle>
            <CardDescription>Unique senders detected</CardDescription>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Pending Cleanup</CardTitle>
            <Shield className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <CardTitle className="text-2xl font-bold">{stats.pendingCleanup}</CardTitle>
            <CardDescription>Actions awaiting your review</CardDescription>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Confidence Score</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <CardTitle className="text-2xl font-bold">
              {stats.confidenceBreakdown.confirmed * 100}%
            </CardTitle>
            <CardDescription>Highest confidence accounts</CardDescription>
          </CardContent>
        </Card>
      </div>

      {/* Confidence Breakdown */}
      <Card>
        <CardHeader>
          <CardTitle>Confidence Breakdown</CardTitle>
          <CardDescription>Reliability of discovered account information</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {CONFIDENCE_LEVELS.map((level) => {
              const count = stats.confidenceBreakdown[level.value as keyof typeof stats.confidenceBreakdown];
              const percentage = stats.totalAccounts > 0 ? (count / stats.totalAccounts) * 100 : 0;
              return (
                <div key={level.value} className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <Badge className={getConfidenceColor(level.value)} variant="outline">
                      {level.label}
                    </Badge>
                    <span className="text-sm text-muted-foreground">{count} accounts</span>
                  </div>
                  <Progress value={percentage} className="w-24 h-2" />
                </div>
              );
            })}
          </div>
        </CardContent>
      </Card>

      {/* Recent Activity */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Activity</CardTitle>
          <CardDescription>Latest actions and discoveries</CardDescription>
        </CardHeader>
        <CardContent>
          {stats.recentActivity && stats.recentActivity.length > 0 ? (
            <div className="space-y-4">
              {stats.recentActivity.map((activity, idx) => (
                <div key={idx} className="flex items-center justify-between py-3 border-b last:border-b-0">
                  <div>
                    <p className="font-medium">{activity.description}</p>
                    <p className="text-sm text-muted-foreground">
                      {formatDistanceToNow(new Date(activity.timestamp))}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 py-4">No recent activity</p>
          )}
        </CardContent>
      </Card>

      {/* Quick Actions */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Ready to Clean Up?</CardTitle>
            <CardDescription>Manage your privacy settings</CardDescription>
          </CardHeader>
          <CardContent>
            <Button asChild>
              <a href="/cleanup">View Cleanup Activities</a>
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Scan for New Accounts</CardTitle>
            <CardDescription>Run a new discovery scan</CardDescription>
          </CardHeader>
          <CardContent>
            <Button asChild>
              <a href="/scanner">Start New Scan</a>
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}