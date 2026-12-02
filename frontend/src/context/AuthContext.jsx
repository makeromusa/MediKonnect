import { createContext, useContext, useEffect, useState } from 'react';
import api from '../api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const saved = localStorage.getItem('mk_user');
    return saved ? JSON.parse(saved) : null;
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem('mk_access');
    if (token && !user) {
      api.get('/auth/me/')
        .then((res) => {
          setUser(res.data);
          localStorage.setItem('mk_user', JSON.stringify(res.data));
        })
        .catch(() => logout());
    }
  }, []);

  const login = async (username, password) => {
    setLoading(true);
    try {
      const { data } = await api.post('/auth/login/', { username, password });
      localStorage.setItem('mk_access', data.access);
      localStorage.setItem('mk_refresh', data.refresh);
      localStorage.setItem('mk_user', JSON.stringify(data.user));
      setUser(data.user);
      return data.user;
    } finally {
      setLoading(false);
    }
  };

  const register = async (payload) => {
    setLoading(true);
    try {
      const { data } = await api.post('/auth/register/', payload);
      localStorage.setItem('mk_access', data.access);
      localStorage.setItem('mk_refresh', data.refresh);
      localStorage.setItem('mk_user', JSON.stringify(data.user));
      setUser(data.user);
      return data.user;
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    localStorage.removeItem('mk_access');
    localStorage.removeItem('mk_refresh');
    localStorage.removeItem('mk_user');
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
