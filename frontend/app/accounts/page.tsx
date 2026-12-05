'use client';

import { useState, useEffect } from 'react';
import { DiscoveredAccount, PaginatedResponse } from '../../types';
import { accountAPI } from '../../lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { PaginationParams } from '../../types';
import { CONFIDENCE_LEVELS, CLEANUP_STATUSES, ACCOUNT_STATUSES } from '../../lib/constants';
import { Badge } from '../../components/ui/badge';
import { Search, ArrowLeft, ArrowRight, User, Shield } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

const DEFAULT_PAGE_SIZE = 10;

const getStatusColor = (status: string) => {
  const config = CLEANUP_STATUSES.find(s => s.value === status);
  return config?.color || 'bg-gray-100 text-gray-800';
};

export default function AccountsPage() {
  const [accounts, setAccounts] = useState<DiscoveredAccount[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(DEFAULT_PAGE_SIZE);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadAccounts();
  }, [page, searchTerm, statusFilter]);

  const loadAccounts = async () => {
    try {
      setLoading(true);
      const params: PaginationParams = { page, limit: pageSize };
      if (searchTerm) params.search = searchTerm;

      const data = await accountAPI.list(params);
      setAccounts(data.items);
      setTotal(data.total);
    } catch (error) {
      console.error('Failed to load accounts', error);
    } finally {
      setLoading(false);
    }
  };

  const getConfidenceLabel = (confidence: number) => {
    if (confidence >= 0.9) return 'confirmed';
    if (confidence >= 0.7) return 'likely';
    if (confidence >= 0.5) return 'possible';
    return 'unverified';
  };

  const getConfidenceDisplay = (account: DiscoveredAccount) => {
    const label = getConfidenceLabel(account.confidence);
    const levels = CONFIDENCE_LEVELS.find(l => l.value === label);
    return levels || CONFIDENCE_LEVELS[3];
  };

  return (
    <div className="container mx-auto p-6 max-w-6xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Discovered Accounts</h1>
        <p className="text-gray-600 mt-1">Explore and manage your discovered online accounts</p>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search by email or domain..."
                value={searchTerm}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => { setSearchTerm(e.target.value); setPage(1); }}
                className="pl-10"
              />
            </div>
            
            <Select value={statusFilter} onValueChange={setStatusFilter}>
              <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="Filter by status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Statuses</SelectItem>
                {ACCOUNT_STATUSES.map((status) => (
                  <SelectItem key={status.value} value={status.value}>
                    {status.label}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Accounts List */}
      {loading ? (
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
      ) : accounts.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center">
            <User className="mx-auto h-12 w-12 text-muted-foreground mb-4" />
            <h3 className="font-medium mb-2">No accounts found</h3>
            <p className="text-gray-500 mb-4">
              {searchTerm || statusFilter !== 'all' 
                ? 'Try adjusting your search or filter criteria' 
                : 'Run a scan to discover your accounts'}
            </p>
            <Button asChild>
              <a href="/scanner">Start Scanning</a>
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4">
          {accounts.map((account) => (
            <Card key={account.id}>
              <CardHeader className="pb-3">
                <div className="flex justify-between items-start">
                  <div>
                    <CardTitle className="text-base">{account.email}</CardTitle>
                    <CardDescription>
                      {account.domain && `${account.category || 'Unknown'} • ${account.domain}`}
                    </CardDescription>
                  </div>
                  <Badge variant="outline">
                    {getConfidenceLabel(account.confidence)}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-4 text-sm text-muted-foreground">
                  <div className="flex items-center">
                    <Shield className="h-4 w-4 mr-1" />
                    Confidence: {Math.round(account.confidence * 100)}%
                  </div>
                  <div className="flex items-center">
                    <User className="h-4 w-4 mr-1" />
                    Status: {account.accountStatus}
                  </div>
                  {account.cleanupStatus && (
                    <div className="flex items-center">
                      <Badge className={getStatusColor(account.cleanupStatus)}>
                        {account.cleanupStatus.replace('_', ' ')}
                      </Badge>
                    </div>
                  )}
                </div>
                
                {account.evidenceType && (
                  <div className="mt-3 text-xs text-gray-500">
                    Detected {formatDistanceToNow(new Date(account.detectedAt))}
                    {account.evidenceType && ` • Evidence: ${account.evidenceType.replace('_', ' ')}`}
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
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