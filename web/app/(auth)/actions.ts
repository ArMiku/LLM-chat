'use server';

import {cookies} from 'next/headers';
import {COOKIE_USER} from "../../utils/constant";
import type {ApiResponse} from "../../apis";
import {User} from "../../components/provider/auth-provider";
import {appConfig} from "../../utils/appConfig";

/**
 * 服务端组件
 */

/**
 * 执行登录操作
 */
export async function loginAction(username: string, password: string) {
    if (process.env.NEXT_PHASE === 'phase-production-build') {
        console.log('构建阶段，不执行')
        return null
    }
    console.log('执行登录操作: username: ' + username + ', password: ' + password);
    const url = `${appConfig.clientHost}/api/auth/login`;
    const options = {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
        },
        body: JSON.stringify({
            username,
            password
        }),
    }
    const resp: ApiResponse<string> = await fetch(url, options).then(resp => resp.json());
    if (resp.code === 200) {
        console.log('登录成功')
        // 使用 cookies 存储登录信息
        await setUserCookieAction(username, resp.data)
    }
    return {
        username: username,
        token: resp.data
    };
}

/**
 * 储存登录用户信息到 cookie
 *
 * @param user 用户信息
 */
export async function setUserCookieAction(user: User) {
    const cookie = await cookies();
    cookie.set(COOKIE_USER,
        JSON.stringify(user),
        {
            path: '/',
            httpOnly: false,
            maxAge: 60 * 60 * 24 * 1
        }
    );
}


/**
 * 清除 cookie 中的登录用户信息
 */
export async function cleanUserCookieAction() {
    const cookie = await cookies();
    cookie.delete(COOKIE_USER)
}

/**
 * 从 cookie 获取登录用户信息
 */
export async function getUserCookieAction() {
    try {
        const cookie = await cookies();
        const userCookie = cookie.get(COOKIE_USER);
        if (userCookie) {
            const user: User = JSON.parse(userCookie.value);
            return user
        }
    } catch (e) {
        console.error('Failed to getUserCookie.', e)
    }
    return null
}