'use client';

import { useState, useEffect } from 'react';
import { CleanupActivity, DiscoveredAccount } from '../../types';
import { cleanupAPI, accountAPI } from '../../lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Delete, Edit, Trash2, RefreshCw, CheckCircle, Clock, XCircle, Download, Mail, Shield, AlertCircle } from 'lucide-react';
import { CLEANUP_ACTIONS, CLEANUP_STATUSES } from '../../lib/constants';
import { formatDistanceToNow } from 'date-fns';

interface CleanupForm {
  detected_account_id: string;
  action: string;
  notes?: string;
}

export default function CleanupPage() {
  const [activities, setActivities] = useState<CleanupActivity[]>([]);
  const [accounts, setAccounts] = useState<Record<string, DiscoveredAccount>>({});
  const [loading, setLoading] = useState(true);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingActivity, setEditingActivity] = useState<CleanupActivity | null>(null);

  useEffect(() => {
    loadActivities();
  }, []);

  const loadActivities = async () => {
    try {
      setLoading(true);
      const data = await cleanupAPI.listActivities({ page: 1, limit: 50 });
      setActivities(data.items);
      
      // Fetch account details for each activity
      for (const activity of data.items) {
        try {
          const account = await accountAPI.get(activity.discoveredAccountId);
          setAccounts(prev => ({ ...prev, [activity.discoveredAccountId]: account }));
        } catch (e) {
          // Skip if account not found
        }
      }
    } catch (error) {
      console.error('Failed to load activities', error);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status: string) => {
    const config = CLEANUP_STATUSES.find(s => s.value === status);
    return config?.color || 'bg-gray-100 text-gray-800';
  };

  const getActionIcon = (action: string) => {
    const icons: Record<string, React.ElementType> = {
      request_deletion: Trash2,
      unsubscribe: RefreshCw,
      download_data: Download,
      disable_ad_personalization: Shield,
      manual_review: AlertCircle,
      mark_as_ignored: XCircle,
      contact_support: Mail
    };
    return icons[action] || AlertCircle;
  };

  const handleUpdateStatus = async (id: string, status: string) => {
    try {
      const updated = await cleanupAPI.updateActivity(id, { status });
      setActivities(prev => prev.map(a => a.id === id ? updated : a));
    } catch (error) {
      console.error('Failed to update activity', error);
    }
  };

  const handleDelete = async (id: string) => {
    if (window.confirm('Are you sure you want to delete this cleanup activity?')) {
      try {
        await cleanupAPI.deleteActivity(id);
        setActivities(prev => prev.filter(a => a.id !== id));
      } catch (error) {
        console.error('Failed to delete activity', error);
      }
    }
  };

  if (loading && activities.length === 0) {
    return (
      <div className="container mx-auto p-6 max-w-6xl">
        <h1 className="text-3xl font-bold mb-6">Cleanup Activities</h1>
        <div className="grid gap-4">
          {[...Array(5)].map((_, i) => (
            <Card key={i}>
              <CardContent className="p-4">
                <div className="h-6 bg-gray-200 rounded animate-pulse mb-2" />
                <div className="h-4 bg-gray-200 rounded animate-pulse mb-2" />
                <div className="h-4 bg-gray-200 rounded animate-pulse w-1/3" />
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto p-6 max-w-6xl space-y-6">
      <div className="flex justify-between items-start">
        <div>
          <h1 className="text-3xl font-bold">Cleanup Activities</h1>
          <p className="text-gray-600 mt-1">Manage your account deletion and privacy requests</p>
        </div>
        <Button>
          <Delete className="h-4 w-4 mr-2" />
          Request Deletion
        </Button>
      </div>

      {activities.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center">
            <RefreshCw className="mx-auto h-12 w-12 text-muted-foreground mb-4" />
            <h3 className="font-medium mb-2">No cleanup activities yet</h3>
            <p className="text-gray-500 mb-4">
              Add cleanup activities to manage your accounts
            </p>
            <Button asChild>
              <a href="/accounts">Browse Accounts</a>
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4">
          {activities.map((activity) => {
            const account = accounts[activity.discoveredAccountId];
            const ActionIcon = getActionIcon(activity.action);
            
            return (
              <Card key={activity.id}>
                <CardHeader className="pb-3">
                  <div className="flex justify-between items-start">
                    <div className="flex items-center space-x-3">
                      <ActionIcon className="h-5 w-5 text-muted-foreground" />
                      <div>
                        <CardTitle className="text-base">
                          {CLEANUP_ACTIONS.find(a => a.value === activity.action)?.label || 'Unknown Action'}
                        </CardTitle>
                        <CardDescription>
                          {account?.email || 'Account not found'}
                        </CardDescription>
                      </div>
                    </div>
                    <Badge className={getStatusColor(activity.status)}>
                      {activity.status.replace('_', ' ')}
                    </Badge>
                  </div>
                </CardHeader>
                
                <CardContent>
                  {activity.notes && (
                    <p className="text-sm text-muted-foreground mb-3">{activity.notes}</p>
                  )}
                  
                  <div className="flex items-center justify-between text-sm text-muted-foreground">
                    <span>Created {formatDistanceToNow(new Date(activity.createdAt))}</span>
                    
                    <div className="flex gap-2">
                      {activity.status !== 'completed' && activity.status !== 'failed' && (
                        <>
                          <Button 
                            variant="ghost" 
                            size="sm"
                            onClick={() => handleUpdateStatus(activity.id, 'in_progress')}
                          >
                            Start
                          </Button>
                          <Button 
                            variant="ghost" 
                            size="sm"
                            onClick={() => handleUpdateStatus(activity.id, 'completed')}
                          >
                            Complete
                          </Button>
                        </>
                      )}
                      <Button 
                        variant="ghost" 
                        size="sm"
                        onClick={() => handleUpdateStatus(activity.id, 'failed')}
                        disabled={activity.status === 'failed'}
                      >
                        Fail
                      </Button>
                      <Button 
                        variant="ghost" 
                        size="sm"
                        onClick={() => handleDelete(activity.id)}
                        className="text-red-600 hover:text-red-700"
                      >
                        Delete
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Stats Summary */}
      <div className="grid gap-4 md:grid-cols-4">
        {CLEANUP_STATUSES.map((status) => {
          const count = activities.filter(a => a.status === status.value).length;
          return (
            <Card key={status.value}>
              <CardContent className="p-4 text-center">
                <Badge className={getStatusColor(status.value)} variant="outline">
                  {status.label}
                </Badge>
                <p className="text-2xl font-bold mt-2">{count}</p>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}