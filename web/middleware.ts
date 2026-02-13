import {NextRequest, NextResponse} from "next/server";

/**
 * 中间件, 运行在服务端
 * 拦截客户端请求
 */
const middleware = (request: NextRequest) => {
    // 中间件目前不做特殊处理，保留用于未来扩展
    return NextResponse.next();
}

export default middleware;

/**
 * 路径拦截配置
 */
export const config = {
    matcher: [
        '/api/:path*',
    ],
}
