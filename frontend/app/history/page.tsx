'use client';

import { useState, useEffect } from 'react';
import { Scan, DiscoveredAccount, EmailSender, PaginationParams } from '../../types';
import { scanAPI, accountAPI } from '../../lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Badge } from '../../components/ui/badge';
import { Clock, RefreshCw, Users, Mail, Calendar, ArrowLeft, ArrowRight } from 'lucide-react';
import { formatDistanceToNow, format } from 'date-fns';

const DEFAULT_PAGE_SIZE = 10;

export default function HistoryPage() {
  const [scans, setScans] = useState<Scan[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(DEFAULT_PAGE_SIZE);
  const [selectedScan, setSelectedScan] = useState<Scan | null>(null);
  const [scanDetails, setScanDetails] = useState<{
    accounts: DiscoveredAccount[];
    senders: EmailSender[];
  } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadScans();
  }, [page]);

  const loadScans = async () => {
    try {
      setLoading(true);
      const data = await scanAPI.list({ page, limit: pageSize });
      setScans(data.items);
      setTotal(data.total);
    } catch (error) {
      console.error('Failed to load scans', error);
    } finally {
      setLoading(false);
    }
  };

  const handleScanSelect = async (scan: Scan) => {
    setSelectedScan(scan);
    try {
      const [accounts, senders] = await Promise.all([
        scanAPI.getDiscoveredAccounts(scan.id),
        scanAPI.getEmailSenders(scan.id)
      ]);
      setScanDetails({ accounts, senders });
    } catch (error) {
      console.error('Failed to load scan details', error);
    }
  };

  const formatScanType = (scanType: string) => {
    return scanType.replace('_', ' ').toUpperCase();
  };

  const getStatusColor = (status: string) => {
    const colors: Record<string, string> = {
      pending: 'bg-gray-100 text-gray-800',
      running: 'bg-blue-100 text-blue-800',
      completed: 'bg-green-100 text-green-800',
      failed: 'bg-red-100 text-red-800',
      cancelled: 'bg-slate-100 text-slate-800',
    };
    return colors[status] || 'bg-gray-100 text-gray-800';
  };

  if (loading && scans.length === 0) {
    return (
      <div className="container mx-auto p-6 max-w-6xl">
        <h1 className="text-3xl font-bold mb-6">Scan History</h1>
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
      <div>
        <h1 className="text-3xl font-bold">Scan History</h1>
        <p className="text-gray-600 mt-1">Review your previous scan results</p>
      </div>

      {/* Scan List */}
      <Card>
        <CardHeader>
          <CardTitle>Scans ({scans.length} of {total})</CardTitle>
          <CardDescription>Your scanning history</CardDescription>
        </CardHeader>
        <CardContent>
          {scans.length === 0 ? (
            <div className="text-center py-8">
              <Calendar className="mx-auto h-12 w-12 text-muted-foreground mb-4" />
              <h3 className="font-medium mb-2">No scans yet</h3>
              <p className="text-gray-500 mb-4">Run your first scan to see history</p>
              <Button asChild>
                <a href="/scanner">Start Scanning</a>
              </Button>
            </div>
          ) : (
            <div className="space-y-4">
              {scans.map((scan) => (
                <div
                  key={scan.id}
                  className={`border rounded-lg p-4 cursor-pointer transition-colors ${
                    selectedScan?.id === scan.id 
                      ? 'border-primary bg-primary/5' 
                      : 'hover:border-gray-200'
                  }`}
                  onClick={() => handleScanSelect(scan)}
                >
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <h3 className="font-medium">
                        {scan.scanType ? formatScanType(scan.scanType.replace('full_', '').replace('quick_', '').replace('service_', '')) : 'SCAN'}
                      </h3>
                      <p className="text-sm text-muted-foreground">
                        Started {scan.startedAt ? format(new Date(scan.startedAt), 'MMM d, yyyy HH:mm') : 'Not started'}
                      </p>
                      {scan.completedAt && (
                        <p className="text-sm text-muted-foreground">
                          Completed {format(new Date(scan.completedAt), 'MMM d, yyyy HH:mm')}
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
                  
                  {scan.results && (
                    <div className="flex gap-4 text-sm text-muted-foreground">
                      <div className="flex items-center">
                        <Users className="h-4 w-4 mr-1" />
                        {scan.results.discoveredAccounts || 0} accounts
                      </div>
                      <div className="flex items-center">
                        <Mail className="h-4 w-4 mr-1" />
                        {scan.results.emailSenders || 0} senders
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Scan Details Modal */}
      {selectedScan && scanDetails && (
        <Card>
          <CardHeader>
            <CardTitle>Scan Details</CardTitle>
            <CardDescription>
              {selectedScan.scanType ? formatScanType(selectedScan.scanType) : 'SCAN'} - {selectedScan.status}
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="grid gap-4 md:grid-cols-2">
              <div>
                <h3 className="font-medium mb-3">Discovered Accounts</h3>
                {scanDetails.accounts.length === 0 ? (
                  <p className="text-gray-500 text-sm">No accounts found</p>
                ) : (
                  <div className="space-y-3">
                    {scanDetails.accounts.map((account) => (
                      <div key={account.id} className="border rounded p-3">
                        <p className="font-medium">{account.email}</p>
                        <p className="text-sm text-muted-foreground">
                          {account.domain} • {account.category}
                        </p>
                        <p className="text-xs text-gray-500">
                          Confidence: {Math.round(account.confidence * 100)}%
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <h3 className="font-medium mb-3">Email Senders</h3>
                {scanDetails.senders.length === 0 ? (
                  <p className="text-gray-500 text-sm">No senders found</p>
                ) : (
                  <div className="space-y-3 max-h-96 overflow-y-auto">
                    {scanDetails.senders.map((sender) => (
                      <div key={sender.id} className="border rounded p-3">
                        <p className="font-medium text-sm">{sender.senderEmail}</p>
                        <p className="text-xs text-muted-foreground">
                          {sender.senderDomain} • {sender.category}
                        </p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="flex justify-end">
              <Button variant="outline" onClick={() => {
                setSelectedScan(null);
                setScanDetails(null);
              }}>
                Close
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Pagination */}
      {total > 0 && (
        <div className="flex justify-center items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPage(p => Math.max(1, p - 1))}
            disabled={page === 1 || loading}
          >
            <ArrowLeft className="h-4 w-4 mr-1" />
            Previous
          </Button>
          
          <span className="text-sm text-muted-foreground">
            Page {page} of {Math.ceil(total / pageSize)}
          </span>
          
          <Button
            variant="outline"
            size="sm"
            onClick={() => setPage(p => Math.min(Math.ceil(total / pageSize), p + 1))}
            disabled={page >= Math.ceil(total / pageSize) || loading}
          >
            Next
            <ArrowRight className="h-4 w-4 ml-1" />
          </Button>
        </div>
      )}
    </div>
  );
}