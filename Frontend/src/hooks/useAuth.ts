import { create } from 'zustand';
import axios from 'axios';

const api = axios.create({ baseURL: '/api' });

interface User {
  id: string;
  name: string;
  email: string;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  accessToken: string | null;

  signIn: (email: string, password: string) => Promise<void>;
  signUp: (name: string, email: string, password: string) => Promise<void>;
  signOut: () => void;
  hydrate: () => void;
  getAccessToken: () => Promise<string | null>;
}

// SHA-256 hash password before sending — raw password never leaves the browser
async function _hashPassword(password: string): Promise<string> {
  const encoder = new TextEncoder();
  const data = encoder.encode(password);
  const hashBuffer = await crypto.subtle.digest('SHA-256', data);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map((b) => b.toString(16).padStart(2, '0')).join('');
}

// Access token lives in memory only (not localStorage)
let _accessToken: string | null = null;

async function _refreshAccessToken(): Promise<string | null> {
  const refreshToken = localStorage.getItem('graphmind_refresh_token');
  if (!refreshToken) return null;

  try {
    const { data } = await api.post('/auth/refresh', { refresh_token: refreshToken });
    _accessToken = data.access_token;
    localStorage.setItem('graphmind_refresh_token', data.refresh_token);
    return _accessToken;
  } catch {
    // Refresh failed — clear everything
    _accessToken = null;
    localStorage.removeItem('graphmind_refresh_token');
    localStorage.removeItem('graphmind_user');
    return null;
  }
}

export const useAuthStore = create<AuthState>((set, _get) => ({
  user: null,
  isAuthenticated: false,
  accessToken: null,

  signIn: async (email: string, password: string) => {
    const hashed = await _hashPassword(password);
    const { data } = await api.post('/auth/signin', { email, password: hashed });
    _accessToken = data.access_token;
    localStorage.setItem('graphmind_refresh_token', data.refresh_token);

    // Fetch user profile
    const { data: user } = await api.get('/auth/me', {
      headers: { Authorization: `Bearer ${_accessToken}` },
    });
    localStorage.setItem('graphmind_user', JSON.stringify(user));
    set({ user, isAuthenticated: true, accessToken: _accessToken });
  },

  signUp: async (name: string, email: string, password: string) => {
    const hashed = await _hashPassword(password);
    const { data } = await api.post('/auth/signup', { name, email, password: hashed });
    _accessToken = data.access_token;
    localStorage.setItem('graphmind_refresh_token', data.refresh_token);

    // Fetch user profile
    const { data: user } = await api.get('/auth/me', {
      headers: { Authorization: `Bearer ${_accessToken}` },
    });
    localStorage.setItem('graphmind_user', JSON.stringify(user));
    set({ user, isAuthenticated: true, accessToken: _accessToken });
  },

  signOut: () => {
    const refreshToken = localStorage.getItem('graphmind_refresh_token');
    // Fire-and-forget logout to revoke refresh token on server
    if (refreshToken && _accessToken) {
      api.post('/auth/logout', { refresh_token: refreshToken }, {
        headers: { Authorization: `Bearer ${_accessToken}` },
      }).catch(() => {});
    }

    _accessToken = null;
    localStorage.removeItem('graphmind_refresh_token');
    localStorage.removeItem('graphmind_user');
    set({ user: null, isAuthenticated: false, accessToken: null });
  },

  hydrate: () => {
    // Restore user from localStorage for immediate UI
    const storedUser = localStorage.getItem('graphmind_user');
    const hasRefreshToken = !!localStorage.getItem('graphmind_refresh_token');

    if (storedUser && hasRefreshToken) {
      try {
        const user = JSON.parse(storedUser) as User;
        set({ user, isAuthenticated: true });

        // Silently refresh the access token in background
        _refreshAccessToken().then((token) => {
          if (token) {
            set({ accessToken: token });
          } else {
            // Refresh failed — session expired
            set({ user: null, isAuthenticated: false, accessToken: null });
            localStorage.removeItem('graphmind_user');
          }
        });
      } catch {
        localStorage.removeItem('graphmind_user');
        localStorage.removeItem('graphmind_refresh_token');
      }
    }
  },

  getAccessToken: async () => {
    if (_accessToken) return _accessToken;
    // Try refreshing
    const token = await _refreshAccessToken();
    if (token) {
      set({ accessToken: token });
    }
    return token;
  },
}));
