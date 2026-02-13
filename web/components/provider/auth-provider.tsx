'use client';

import React, {
    createContext, ReactNode,
    useCallback, useContext,
    useEffect, useMemo, useState
} from 'react';
import {useRouter} from "next/navigation";
import {
    getUserCookieAction,
    cleanUserCookieAction,
    setUserCookieAction
} from "../../app/(auth)/actions";
import {loginAPI, logoutAPI} from "../../apis/user-api";
import {message} from "antd";
import {appConfig} from "../../utils/appConfig";

export interface User {
    username: string;
    email?: string;
    token: string;
}

interface AuthContextType {
    user: User | null;
    login: (username: string, password: string) => Promise<User | undefined>;
    logout: () => Promise<void>;
    isLogin: boolean;
    loading: boolean;
    showAuthModal: boolean;
    setShowAuthModal: (show: boolean) => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const useAuth = () => {
    const context = useContext(AuthContext)
    if (context === undefined) {
        throw new Error('useAuth 必须在 AuthProvider 内使用！');
    }
    return context;
}


/**
 * 用户信息 鉴权 Provider
 * @constructor
 */
const AuthProvider = ({children}: { children: ReactNode }) => {
    const [user, setUser] = useState<User | null>(null);
    const [loading, setLoading] = useState<boolean>(true);
    const [showAuthModal, setShowAuthModal] = useState<boolean>(false);
    const router = useRouter();

    // 仅在客户端加载时检查 cookie
    useEffect(() => {
        const fetchUser = async () => {
            try {
                const user = await getUserCookieAction();
                if (user) {
                    // 验证 token 是否有效（通过尝试获取会话列表）
                    try {
                        const testResp = await fetch(`${appConfig.apiBaseUrl}/api/v1/conversations?page=1&page_size=1`, {
                            headers: {
                                "Authorization": `Bearer ${user.token}`,
                            },
                        });
                        
                        if (testResp.status === 401) {
                            // Token 无效，清除 cookie
                            await cleanUserCookieAction();
                            setUser(null);
                        } else {
                            // Token 有效，设置用户状态
                            setUser(user);
                        }
                    } catch (e) {
                        // 验证失败，清除 cookie
                        console.error('Token validation failed', e);
                        await cleanUserCookieAction();
                        setUser(null);
                    }
                }
            } catch (e) {
                console.error('Failed to get user cookie', e);
                setUser(null);
            } finally {
                setLoading(false);
            }
        };
        fetchUser().then();
    }, []);

    // 使用 useCallback 避免函数引用变化
    const login = useCallback(async (emailOrUsername: string, password: string) => {
            const resp = await loginAPI({email: emailOrUsername, password});
            if (resp.code === 200) {
                const u: User = {
                    username: resp.data.username, 
                    email: resp.data.email,
                    token: resp.data.token
                }
                // 先保存到 cookie
                await setUserCookieAction(u);
                // 再更新状态
                setUser(u);
                return u
            } else {
                setUser(null)
            }
        }, [])

    const logout = useCallback(async () => {
        const resp = await logoutAPI()
        if (resp.code == 200) {
            setUser(null)
            await cleanUserCookieAction()
            message.success('已退出登录')
        } else {
            message.error(resp.message)
        }
    }, []);

    // 使用 useMemo 避免 value 对象引用变化
    const value = useMemo(() => ({
        user,
        login,
        logout,
        isLogin: !!user,
        loading,
        showAuthModal,
        setShowAuthModal
    }), [user, login, logout, loading, showAuthModal])

    return (
        <AuthContext.Provider value={value}>
            {children}
        </AuthContext.Provider>
    );
};

export default AuthProvider;