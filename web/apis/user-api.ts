import type {ApiResponse} from "./index";
import {clientFetcher} from "../utils/fetcher";


/**
 * 注册参数
 */
export interface RegisterParam {
    username: string;
    email?: string;
    password: string;
}

/**
 * 登录参数
 */
export interface LoginParam {
    email: string;
    password: string;
}

/**
 * 登录响应
 */
export interface LoginResponse {
    token: string;
    username: string;
    email?: string;
}

/**
 * 已登录用户信息
 */
export interface LoginUser {
    username: string;
    email?: string;
    token: string;
}

/**
 * 用户注册 API
 */
export const registerAPI = async ({username, email, password}: RegisterParam) => {
    const url = `/api/v1/user/register`;
    const options = {
        method: "POST",
        body: JSON.stringify({
            username,
            email,
            password,
        }),
    }
    const response: ApiResponse<string> = await clientFetcher(url, options);
    return response;
}

/**
 * 用户登录 API
 */
export const loginAPI = async ({email, password}: LoginParam) => {
    const url = `/api/v1/user/login`;
    const options = {
        method: "POST",
        body: JSON.stringify({
            email,
            password
        }),
    }
    const response: ApiResponse<LoginResponse> = await clientFetcher(url, options);
    return response;
}


/**
 * 退出登录 API
 */
export const logoutAPI = async () => {
    const url = `/api/v1/user/logout`;
    const options = {
        method: "POST",
    }
    const response: ApiResponse<void> = await clientFetcher(url, options);
    return response;
}