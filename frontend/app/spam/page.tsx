'use client';

import { useState, useEffect } from 'react';
import { EmailSender, PaginatedResponse, SpamCategoryBreakdown, SpamTrend } from '../../types';
import { spamAPI } from '../../lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../../components/ui/card';
import { Button } from '../../components/ui/button';
import { Input } from '../../components/ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../../components/ui/select';
import { Badge } from '../../components/ui/badge';
import { Progress } from '../../components/ui/progress';
import { PaginationParams } from '../../types';
import { Search, Filter, ArrowLeft, ArrowRight, Mail, BarChart3 } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

const DEFAULT_PAGE_SIZE = 15;

export default function SpamPage() {
  const [senders, setSenders] = useState<EmailSender[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(DEFAULT_PAGE_SIZE);
  const [searchTerm, setSearchTerm] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('all');
  const [categories, setCategories] = useState<SpamCategoryBreakdown[]>([]);
  const [trends, setTrends] = useState<SpamTrend[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, [page, searchTerm, categoryFilter]);

  const loadData = async () => {
    try {
      setLoading(true);
      
      // Load senders
      const params: PaginationParams = { page, limit: pageSize };
      if (searchTerm) params.search = searchTerm;
      
      const data = await spamAPI.listSenders(params);
      setSenders(data.items);
      setTotal(data.total);
      
      // Load analytics
      const [cats, trnds] = await Promise.all([
        spamAPI.getCategories(),
        spamAPI.getTrends(6)
      ]);
      setCategories(cats);
      setTrends(trnds);
    } catch (error) {
      console.error('Failed to load spam data', error);
    } finally {
      setLoading(false);
    }
  };

  const getCategoryColor = (category: string) => {
    const colors: Record<string, string> = {
      'Marketing/Spam': 'bg-red-100 text-red-800',
      'Notification': 'bg-blue-100 text-blue-800',
      'Newsletter': 'bg-purple-100 text-purple-800',
      'Security': 'bg-green-100 text-green-800',
      'Finance': 'bg-emerald-100 text-emerald-800',
      'Social Media': 'bg-pink-100 text-pink-800',
      'Other': 'bg-gray-100 text-gray-800',
    };
    return colors[category] || 'bg-gray-100 text-gray-800';
  };

  return (
    <div className="container mx-auto p-6 max-w-6xl space-y-6">
      <div>
        <h1 className="text-3xl font-bold">Spam & Senders</h1>
        <p className="text-gray-600 mt-1">Analyze and manage email senders</p>
      </div>

      {/* Analytics Overview */}
      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Sender Categories</CardTitle>
            <CardDescription>Breakdown by category</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {categories.map((cat) => (
                <div key={cat.category} className="flex items-center justify-between">
                  <span className="text-sm">{cat.category}</span>
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-muted-foreground">{cat.count}</span>
                    <div className="w-20 h-2 bg-gray-200 rounded">
                      <div 
                        className="h-full rounded" 
                        style={{ width: `${cat.percentage}%` }}
                      />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Sender Trends</CardTitle>
            <CardDescription>Last 6 months</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={200}>
              <LineChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="month" />
                <YAxis />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="senders"
                  stroke="#6366f1"
                  strokeWidth={2}
                  dot={{ r: 4 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex flex-col md:flex-row gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-3 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search by sender email or domain..."
                value={searchTerm}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => { setSearchTerm(e.target.value); setPage(1); }}
                className="pl-10"
              />
            </div>
            
            <Select value={categoryFilter} onValueChange={setCategoryFilter}>
              <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="Filter by category" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Categories</SelectItem>
                {categories.map((cat) => (
                  <SelectItem key={cat.category} value={cat.category}>
                    {cat.category}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* Senders List */}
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
      ) : senders.length === 0 ? (
        <Card>
          <CardContent className="p-8 text-center">
            <Mail className="mx-auto h-12 w-12 text-muted-foreground mb-4" />
            <h3 className="font-medium mb-2">No senders found</h3>
            <p className="text-gray-500">
              {searchTerm || categoryFilter !== 'all' 
                ? 'Try adjusting your search or filter criteria' 
                : 'Run a scan to discover email senders'}
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4">
          {senders.map((sender) => (
            <Card key={sender.id}>
              <CardContent className="p-4">
                <div className="flex justify-between items-start mb-2">
                  <div>
                    <h4 className="font-medium">{sender.senderEmail}</h4>
                    {sender.displayName && (
                      <p className="text-sm text-muted-foreground">{sender.displayName}</p>
                    )}
                  </div>
                  <Badge className={getCategoryColor(sender.category || 'Other')}>
                    {sender.category || 'Unknown'}
                  </Badge>
                </div>
                
                <div className="flex flex-wrap gap-4 text-sm text-muted-foreground">
                  {sender.senderDomain && (
                    <div className="flex items-center">
                      <Mail className="h-4 w-4 mr-1" />
                      {sender.senderDomain}
                    </div>
                  )}
                  <div className="flex items-center">
                    <Mail className="h-4 w-4 mr-1" />
                    Message count: {sender.messageCount}
                  </div>
                  <div className="flex items-center">
                    Confidence: {Math.round(sender.classificationConfidence * 100)}%
                  </div>
                </div>

                <div className="mt-3">
                  <div className="flex justify-between text-xs text-muted-foreground mb-1">
                    <span>Detection</span>
                    <span>{formatDistanceToNow(new Date(sender.firstDetectedAt))}</span>
                  </div>
                  <Progress value={Math.round(sender.classificationConfidence * 100)} className="h-2" />
                </div>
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