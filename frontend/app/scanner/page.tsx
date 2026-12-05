'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { isAxiosError } from 'axios';
import { Scan, DiscoveredAccount, EmailSender } from '../../types';
import { scanAPI, accountAPI } from '../../lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Progress } from '../../components/ui/progress';
import { Input } from '../../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { SCAN_TYPES, SCAN_STATUSES } from '../../lib/constants';
import { Badge } from '../../components/ui/badge';
import { Clock, Play, RefreshCw, Users, Mail, Settings } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

export default function ScannerPage() {
  const router = useRouter();
  const [scans, setScans] = useState<Scan[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedScan, setSelectedScan] = useState<Scan | null>(null);
  const [scanType, setScanType] = useState('full_scan');
  const [runningScan, setRunningScan] = useState(false);

  useEffect(() => {
    loadScans();
  }, []);

  const loadScans = async () => {
    try {
      setLoading(true);
      const data = await scanAPI.list({ page: 1, limit: 10 });
      setScans(data.items);
      if (data.items.length > 0) {
        setSelectedScan(data.items[0]);
        // Resume live polling if the latest scan is still executing
        const active = data.items.find(s => s.status === 'pending' || s.status === 'running');
        if (active) {
          pollScanStatus(active.id);
        }
      }
    } catch (error) {
      console.error('Failed to load scans', error);
      // If unauthorized, redirect to login
      if (isAxiosError(error) && error.response?.status === 401) {
        const callbackUrl = encodeURIComponent('/scanner');
        router.replace(`/login?callbackUrl=${callbackUrl}`);
        return;
      }
    } finally {
      setLoading(false);
    }
  };

  const handleNewScan = async () => {
    try {
      setRunningScan(true);
      const newScan = await scanAPI.create(scanType);
      setScans([newScan, ...scans]);
      setSelectedScan(newScan);
      // Poll for completion
      pollScanStatus(newScan.id);
    } catch (error) {
      console.error('Failed to create scan', error);
    } finally {
      setRunningScan(false);
    }
  };

  const pollScanStatus = async (scanId: string) => {
    const interval = setInterval(async () => {
      try {
        const scan = await scanAPI.get(scanId);
        // Update the list (and the details panel) with real progress on every poll
        setScans(prev => prev.map(s => s.id === scanId ? scan : s));
        setSelectedScan(prev => (prev && prev.id === scanId) ? scan : prev);
        if (['completed', 'failed', 'cancelled'].includes(scan.status)) {
          clearInterval(interval);
        }
      } catch (error) {
        clearInterval(interval);
      }
    }, 2000);
    return () => clearInterval(interval);
  };

  const getStatusColor = (status: string) => {
    const config = SCAN_STATUSES.find(s => s.value === status);
    return config?.color || 'bg-gray-100 text-gray-800';
  };

  const formatScanType = (scanType: string) => {
    return scanType.replace('_', ' ').toUpperCase();
  };

  if (loading && scans.length === 0) {
    return (
      <div className="container mx-auto p-6 max-w-6xl">
        <h1 className="text-3xl font-bold mb-6">Account Scanner</h1>
        <div className="grid gap-6">
          <Card>
            <CardContent className="p-6">
              <div className="h-8 bg-gray-200 rounded animate-pulse mb-4" />
              <div className="space-y-4">
                {[...Array(3)].map((_, i) => (
                  <div key={i} className="h-12 bg-gray-200 rounded animate-pulse" />
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto p-6 max-w-6xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Account Scanner</h1>
        <p className="text-gray-600 mt-1">Discover accounts and services linked to your email</p>
      </div>

      {/* Scan Configuration */}
      <Card>
        <CardHeader>
          <CardTitle>Start a New Scan</CardTitle>
          <CardDescription>Choose scan type and start discovery</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <label className="text-sm font-medium mb-2 block">Scan Type</label>
              <Select value={scanType} onValueChange={setScanType}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {SCAN_TYPES.map((type) => (
                    <SelectItem key={type.value} value={type.value}>
                      {type.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            
            <div className="flex items-end">
              <Button onClick={handleNewScan} disabled={runningScan} className="w-full">
                {runningScan ? (
                  <>
                    <RefreshCw className="mr-2 h-4 w-4 animate-spin" />
                    Scanning...
                  </>
                ) : (
                  <>
                    <Play className="mr-2 h-4 w-4" />
                    Start Scan
                  </>
                )}
              </Button>
            </div>
          </div>
          
          {SCAN_TYPES.map((type) => (
            <div key={type.value} className="text-sm text-muted-foreground">
              <strong>{type.label}:</strong> {type.description}
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Recent Scans */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Scans</CardTitle>
          <CardDescription>
            {scans.length === 0 ? 'No scans yet' : `${scans.length} scan${scans.length > 1 ? 's' : ''} performed`}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {scans.length === 0 ? (
            <p className="text-gray-500 py-4">No scans have been performed yet.</p>
          ) : (
            <div className="space-y-4">
              {scans.map((scan) => (
                <div 
                  key={scan.id} 
                  className={`border rounded-lg p-4 cursor-pointer transition-colors ${
                    selectedScan?.id === scan.id ? 'border-primary bg-primary/5' : 'hover:border-gray-200'
                  }`}
                  onClick={() => setSelectedScan(scan)}
                >
                  <div className="flex justify-between items-start">
                    <div>
                      <h3 className="font-medium">
                        {scan.scanType ? formatScanType(scan.scanType.replace('full_', '').replace('quick_', '').replace('service_', '')) : 'SCAN'}
                      </h3>
                      <p className="text-sm text-muted-foreground">
                        Started {scan.startedAt ? formatDistanceToNow(new Date(scan.startedAt)) : 'Not started'}
                      </p>
                      {scan.completedAt && (
                        <p className="text-sm text-muted-foreground">
                          Completed {formatDistanceToNow(new Date(scan.completedAt))}
                        </p>
                      )}
                      {scan.errorMessage && (
                        <p className="text-sm text-red-600">{scan.errorMessage}</p>
                      )}
                    </div>
                    <Badge className={getStatusColor(scan.status)}>
                      {scan.status}
                    </Badge>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Scan Details */}
      {selectedScan && (
        <Card>
          <CardHeader>
            <CardTitle>Scan Details</CardTitle>
            <CardDescription>
              {selectedScan.scanType ? formatScanType(selectedScan.scanType) : 'SCAN'} - {selectedScan.status}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div>
              <h3 className="font-medium mb-3">Progress</h3>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span>
                    {selectedScan.status === 'completed' || selectedScan.status === 'failed' || selectedScan.status === 'cancelled'
                      ? 'Messages processed'
                      : 'Processing messages'}
                  </span>
                  <span>
                    {selectedScan.results?.processedMessages ?? 0} / {selectedScan.results?.totalMessages ?? 0}
                  </span>
                </div>
                <Progress
                  value={
                    selectedScan.status === 'completed'
                      ? 100
                      : selectedScan.results?.progress ?? 0
                  }
                />
                {selectedScan.status === 'running' && (
                  <p className="text-xs text-muted-foreground">
                    Scanning your Gmail metadata{selectedScan.results?.phase ? ` — ${selectedScan.results.phase}` : ''}…
                  </p>
                )}
                {selectedScan.status === 'pending' && (
                  <p className="text-xs text-muted-foreground">Queued — starting shortly…</p>
                )}
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <div className="text-center p-4 bg-muted rounded-lg">
                <Users className="mx-auto h-8 w-8 mb-2 text-muted-foreground" />
                <p className="text-2xl font-bold">{selectedScan.results?.discoveredAccounts || 0}</p>
                <p className="text-sm text-muted-foreground">Accounts</p>
              </div>
              
              <div className="text-center p-4 bg-muted rounded-lg">
                <Mail className="mx-auto h-8 w-8 mb-2 text-muted-foreground" />
                <p className="text-2xl font-bold">{selectedScan.results?.emailSenders || 0}</p>
                <p className="text-sm text-muted-foreground">Senders</p>
              </div>
              
              <div className="text-center p-4 bg-muted rounded-lg">
                <Settings className="mx-auto h-8 w-8 mb-2 text-muted-foreground" />
                <p className="text-2xl font-bold">{selectedScan.results?.servicesFound || 0}</p>
                <p className="text-sm text-muted-foreground">Services</p>
              </div>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <h3 className="font-medium mb-2">Recommendations</h3>
                {selectedScan.results?.recommendations && selectedScan.results.recommendations.length > 0 ? (
                  <ul className="space-y-1 text-sm">
                    {selectedScan.results.recommendations.map((rec, idx) => (
                      <li key={idx} className="flex items-start">
                        <span className="text-muted-foreground mr-2">•</span>
                        {rec}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-gray-500 text-sm">No recommendations yet</p>
                )}
              </div>
              
              <div>
                <Button asChild>
                  <a href="/accounts">View All Accounts</a>
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}