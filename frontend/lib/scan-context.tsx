'use client';

import { createContext, useContext, useEffect, useState, ReactNode } from 'react';
import { scanAPI, gmailAPI } from './api';
import { Scan, ScanResults, DiscoveredAccount, EmailSender } from '../types';

interface ScanContextType {
  activeScan: Scan | null;
  scanResults: ScanResults | null;
  discoveredAccounts: DiscoveredAccount[];
  emailSenders: EmailSender[];
  isScanning: boolean;
  scanProgress: number;
  startScan: (scanType: string) => Promise<void>;
  cancelScan: () => Promise<void>;
  refreshScanResults: () => Promise<void>;
  clearResults: () => void;
  isGmailConnected: boolean;
  gmailConnectionStatus: 'connected' | 'disconnected' | 'loading';
}

const ScanContext = createContext<ScanContextType | null>(null);

export function ScanProvider({ children }: { children: ReactNode }) {
  const [activeScan, setActiveScan] = useState<Scan | null>(null);
  const [scanResults, setScanResults] = useState<ScanResults | null>(null);
  const [discoveredAccounts, setDiscoveredAccounts] = useState<DiscoveredAccount[]>([]);
  const [emailSenders, setEmailSenders] = useState<EmailSender[]>([]);
  const [isScanning, setIsScanning] = useState(false);
  const [scanProgress, setScanProgress] = useState(0);
  const [isGmailConnected, setIsGmailConnected] = useState(false);
  const [gmailConnectionStatus, setGmailConnectionStatus] = useState<'connected' | 'disconnected' | 'loading'>('loading');

  useEffect(() => {
    const checkGmailStatus = async () => {
      try {
        const connection = await gmailAPI.getConnection();
        setIsGmailConnected(!!connection);
        setGmailConnectionStatus(connection ? 'connected' : 'disconnected');
      } catch (error) {
        setIsGmailConnected(false);
        setGmailConnectionStatus('disconnected');
      }
    };

    checkGmailStatus();
  }, []);

  const startScan = async (scanType: string = 'full_scan') => {
    setIsScanning(true);
    setScanProgress(0);

    try {
      const scan = await scanAPI.create(scanType);
      setActiveScan(scan);

      // Poll for completion
      let currentScan = scan;
      const maxIterations = 60; // 5 minutes max
      let iterations = 0;

      while (currentScan.status === 'running' || currentScan.status === 'pending') {
        if (iterations >= maxIterations) break;

        currentScan = await scanAPI.get(scan.id);
        setActiveScan(currentScan);
        setScanProgress(Math.min(90, (iterations / maxIterations) * 100));
        iterations++;

        if (currentScan.status === 'completed') {
          const results = await scanAPI.getResults(scan.id);
          const accounts = await scanAPI.getDiscoveredAccounts(scan.id);
          const senders = await scanAPI.getEmailSenders(scan.id);

          setScanResults(results);
          setDiscoveredAccounts(accounts);
          setEmailSenders(senders);
          setScanProgress(100);
          break;
        }

        if (currentScan.status === 'failed') {
          setScanProgress(0);
          break;
        }

        await new Promise(resolve => setTimeout(resolve, 2000));
      }
    } catch (error) {
      console.error('Scan error:', error);
    } finally {
      setIsScanning(false);
    }
  };

  const cancelScan = async () => {
    if (!activeScan) return;

    try {
      await scanAPI.delete(activeScan.id);
      setActiveScan(null);
      setScanProgress(0);
    } catch (error) {
      console.error('Cancel scan error:', error);
    }
  };

  const refreshScanResults = async () => {
    if (!activeScan) return;

    try {
      const results = await scanAPI.getResults(activeScan.id);
      const accounts = await scanAPI.getDiscoveredAccounts(activeScan.id);
      const senders = await scanAPI.getEmailSenders(activeScan.id);

      setScanResults(results);
      setDiscoveredAccounts(accounts);
      setEmailSenders(senders);
    } catch (error) {
      console.error('Refresh results error:', error);
    }
  };

  const clearResults = () => {
    setActiveScan(null);
    setScanResults(null);
    setDiscoveredAccounts([]);
    setEmailSenders([]);
    setScanProgress(0);
  };

  return (
    <ScanContext.Provider value={{
      activeScan,
      scanResults,
      discoveredAccounts,
      emailSenders,
      isScanning,
      scanProgress,
      startScan,
      cancelScan,
      refreshScanResults,
      clearResults,
      isGmailConnected,
      gmailConnectionStatus,
    }}>
      {children}
    </ScanContext.Provider>
  );
}

export function useScan() {
  const context = useContext(ScanContext);
  if (!context) {
    throw new Error('useScan must be used within a ScanProvider');
  }
  return context;
}