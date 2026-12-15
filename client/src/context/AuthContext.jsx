import { API_ORIGIN } from '@/apiOrigin';
import { createContext, useContext, useState, useEffect } from 'react';
import axios from 'axios';

// CRITICAL: Set axios base URL globally for ALL requests including login
axios.defaults.baseURL = API_ORIGIN;

const AuthContext = createContext(null);

export const useAuth = () => {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within AuthProvider');
    }
    return context;
};

export const AuthProvider = ({ children }) => {
    const [user, setUser] = useState(null);
    const [token, setToken] = useState(localStorage.getItem('token'));
    const [loading, setLoading] = useState(true);

    useEffect(()=>{
        let pending;
        const id=axios.interceptors.response.use(x=>x,async err=>{
            const c=err.config,rt=localStorage.getItem('refresh');
            if(!rt||err.response?.status!==401||!c||c.retried||/auth\/(login|refresh|mfa)/.test(c.url))throw err;
            c.retried=true;
            pending??=axios.post('/api/auth/refresh',{refreshToken:rt}).then(({data})=>{
                localStorage.setItem('refresh',data.refreshToken);localStorage.setItem('token',data.token);setToken(data.token);return data.token;
            }).finally(()=>pending=null);
            c.headers.Authorization='Bearer '+await pending;
            return axios(c)
        });
        return ()=>axios.interceptors.response.eject(id)
    },[]);
    // Configure axios defaults
    useEffect(() => {
        if (token) {
            axios.defaults.headers.common['Authorization'] = `Bearer ${token}`;

            // Fetch current user on mount
            getCurrentUser();
        } else {
            setLoading(false);
        }
    }, [token]);

    const getCurrentUser = async () => {
        try {
            const response = await axios.get('/api/auth/me');
            setUser(response.data.user);
        } catch (error) {
            console.error('Failed to fetch user:', error);
            // Token might be expired, clear it
            logout();
        } finally {
            setLoading(false);
        }
    };

    const login = async (employeeId, password, proof) => {
        try {
            console.log('Attempting login with:', employeeId);
            const response = proof ? await axios.post('/api/auth/mfa/verify',proof) : await axios.post('/api/auth/login', { employeeId, password });
            if(response.data.mfaRequired)return response.data;
            if(response.data.refreshToken)localStorage.setItem('refresh',response.data.refreshToken);

            const { token: newToken, user: userData } = response.data;

            setToken(newToken);
            setUser(userData);
            localStorage.setItem('token', newToken);
            axios.defaults.headers.common['Authorization'] = `Bearer ${newToken}`;

            return { success: true, user: userData };
        } catch (error) {
            console.error('Login error:', error);
            return {
                success: false,
                error: error.response?.data?.error || error.message || 'Login failed'
            };
        }
    };

    const logout = () => {
        if(localStorage.refresh) axios.post('/api/auth/logout',{refreshToken:localStorage.refresh},{retried:true}).catch(()=>{});
        setToken(null);
        setUser(null);
        localStorage.removeItem('token'); localStorage.removeItem('refresh');
        delete axios.defaults.headers.common['Authorization'];
    };

    const isAuthenticated = !!token && !!user;

    const hasRole = (roles) => {
        if (!user) return false;
        if (typeof roles === 'string') return user.role === roles;
        return roles.includes(user.role);
    };

    const value = {
        user,
        token,
        loading,
        isAuthenticated,
        hasRole,
        login,
        logout,
        getCurrentUser
    };

    return (
        <AuthContext.Provider value={value}>
            {children}
        </AuthContext.Provider>
    );
};
