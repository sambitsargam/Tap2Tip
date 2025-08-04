import React, { createContext, useContext, ReactNode } from 'react';
import axios, { AxiosInstance } from 'axios';

interface Creator {
  id: number;
  telegram_id: number;
  username: string;
  hathor_address: string;
  total_received: string;
  created_at: string;
}

interface Supporter {
  id: number;
  telegram_id: number;
  username: string;
  total_tipped: string;
  created_at: string;
}

interface TipRecord {
  id: number;
  supporter_id: number;
  creator_id: number;
  amount: string;
  tx_hash: string;
  created_at: string;
  creator?: Creator;
  supporter?: Supporter;
}

interface LeaderboardEntry {
  username: string;
  total_received?: string;
  total_tipped?: string;
  rank: number;
}

interface ApiContextType {
  // Creator operations
  registerCreator: (hathorAddress: string) => Promise<Creator>;
  getCreator: (telegramId: number) => Promise<Creator | null>;
  
  // Supporter operations
  getSupporter: (telegramId: number) => Promise<Supporter | null>;
  
  // Tip operations
  createTip: (creatorUsername: string, amount: string) => Promise<{ success: boolean; message: string }>;
  getUserTips: (telegramId: number) => Promise<TipRecord[]>;
  
  // Leaderboard operations
  getTopCreators: (limit?: number) => Promise<LeaderboardEntry[]>;
  getTopSupporters: (limit?: number) => Promise<LeaderboardEntry[]>;
  
  // Statistics
  getStats: () => Promise<{
    total_creators: number;
    total_supporters: number;
    total_tips: number;
    total_volume: string;
  }>;
}

const ApiContext = createContext<ApiContextType | null>(null);

interface ApiProviderProps {
  children: ReactNode;
}

export const ApiProvider: React.FC<ApiProviderProps> = ({ children }) => {
  const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';
  
  const apiClient: AxiosInstance = axios.create({
    baseURL: API_BASE_URL,
    timeout: 10000,
    headers: {
      'Content-Type': 'application/json',
    },
  });

  // Add Telegram Web App auth header
  apiClient.interceptors.request.use((config) => {
    if (typeof window !== 'undefined' && window.Telegram?.WebApp?.initData) {
      config.headers['X-Telegram-Init-Data'] = window.Telegram.WebApp.initData;
    }
    return config;
  });

  const registerCreator = async (hathorAddress: string): Promise<Creator> => {
    const response = await apiClient.post('/creators/register', {
      hathor_address: hathorAddress
    });
    return response.data;
  };

  const getCreator = async (telegramId: number): Promise<Creator | null> => {
    try {
      const response = await apiClient.get(`/creators/${telegramId}`);
      return response.data;
    } catch (error: any) {
      if (error.response?.status === 404) {
        return null;
      }
      throw error;
    }
  };

  const getSupporter = async (telegramId: number): Promise<Supporter | null> => {
    try {
      const response = await apiClient.get(`/supporters/${telegramId}`);
      return response.data;
    } catch (error: any) {
      if (error.response?.status === 404) {
        return null;
      }
      throw error;
    }
  };

  const createTip = async (creatorUsername: string, amount: string): Promise<{ success: boolean; message: string }> => {
    const response = await apiClient.post('/tips/create', {
      creator_username: creatorUsername,
      amount: amount
    });
    return response.data;
  };

  const getUserTips = async (telegramId: number): Promise<TipRecord[]> => {
    const response = await apiClient.get(`/tips/user/${telegramId}`);
    return response.data;
  };

  const getTopCreators = async (limit: number = 10): Promise<LeaderboardEntry[]> => {
    const response = await apiClient.get(`/leaderboard/creators?limit=${limit}`);
    return response.data;
  };

  const getTopSupporters = async (limit: number = 10): Promise<LeaderboardEntry[]> => {
    const response = await apiClient.get(`/leaderboard/supporters?limit=${limit}`);
    return response.data;
  };

  const getStats = async () => {
    const response = await apiClient.get('/stats');
    return response.data;
  };

  const value: ApiContextType = {
    registerCreator,
    getCreator,
    getSupporter,
    createTip,
    getUserTips,
    getTopCreators,
    getTopSupporters,
    getStats
  };

  return (
    <ApiContext.Provider value={value}>
      {children}
    </ApiContext.Provider>
  );
};

export const useApi = (): ApiContextType => {
  const context = useContext(ApiContext);
  if (!context) {
    throw new Error('useApi must be used within an ApiProvider');
  }
  return context;
};
