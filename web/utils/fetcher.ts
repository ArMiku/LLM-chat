import {ApiResponse} from "../apis";
import {getUserCookieAction} from "../app/(auth)/actions";
import {appConfig} from "./appConfig";
import Cookies from "js-cookie";
import {COOKIE_USER} from "./constant";
import {User} from "../components/provider/auth-provider";

/**
 * 封装客户端组件 Fetch
 *
 * @param url
 * @param options
 */
export async function clientFetcher(url: string, options: RequestInit = {}): Promise<ApiResponse> {

    let token: string = '' ;
    const userCookie = Cookies.get(COOKIE_USER);
    if (userCookie) {
        try {
            const user: User = JSON.parse(userCookie);
            token = user.token
        } catch (e) {
            console.error('Failed to parse user cookie.', e)
        }
    }

    const headers: HeadersInit = {
        "Content-Type": "application/json",
        ...options.headers
    };

    // 只在有 token 时才添加 Authorization header
    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    const res = await fetch(`${appConfig.apiBaseUrl}${url}`, {
        ...options,
        headers,
    });

    if (res.status === 401) {
        return Promise.reject(new Error('Unauthorized'));
    }

    if (!res.ok) {
        throw new Error('API error');
    }

    const apiResponse: ApiResponse = await res.json();
    if (apiResponse.code === 401) {
        return Promise.reject(new Error('Unauthorized'));
    }
    return apiResponse;
}


/**
 * 封装服务端组件 Fetch
 *
 * 用于在 服务组件 fetch api/route
 *
 * @param url
 * @param options
 */
export async function serverFetcher(url: string, options: RequestInit = {}): Promise<ApiResponse> {

    const userCookie = await getUserCookieAction();
    const token = userCookie?.token || '';
    if (!token) {
        return Promise.reject(new Error('Unauthorized'));
    }

    const headers: HeadersInit = {
        "Content-Type": "application/json",
        ...options.headers
    };

    // 添加 Authorization header
    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    const res = await fetch(`${appConfig.clientHost}${url}`, {
        ...options,
        headers,
    });

    if (res.status === 401) {
        return Promise.reject(new Error('Unauthorized'));
    }

    if (!res.ok) {
        throw new Error('API error');
    }

    const apiResponse: ApiResponse = await res.json();
    if (apiResponse.code === 401) {
        return Promise.reject(new Error('Unauthorized'));
    }
    return apiResponse;
}
