import type {ApiResponse} from "./index";
import {clientFetcher} from "../utils/fetcher";


/**
 * 会话记录
 */
export interface ChatRecord {
    id: string;
    name: string;
    created_at: number;
    updated_at: number;
}

/**
 * 流式对话入参
 */
export interface StreamChatParam {
    conversation_id?: string;
    query: string;
    model: string;
    response_mode?: string;
    inputs?: {
        enable_reasoning?: boolean;
        enable_search?: boolean;
        dataset_ids?: string[];
    };
    auto_generate_name?: boolean;
}

/**
 * 对话消息返参
 */
export interface MessageVO {
    id: string;
    conversation_id: string;
    role: string;
    content: string;
    reasoning_content?: string;
    finish_reason?: string;
    model?: string;
    created_at: number;
}

export type UserAgentMessage = {
    type: 'user';
    id: string;
    content: string;
    reasoningContent?: string;
    chatId?: string;
    openReasoning?: boolean;
    openSearch?: boolean;
    knowledgeBaseIds?: string[];
};

export type AIAgentMessage = {
    type: 'ai';
    id: string;
    content: string;
    reasoningContent?: string;
    finishReason?: string;
    chatId?: string;
    loading?: boolean;
    openReasoning?: boolean;
    openSearch?: boolean;
    knowledgeBaseIds?: string[];
};

export type AgentMessage = UserAgentMessage | AIAgentMessage;

export type BubbleMessage = {
    role: string;
};




/**
 * 查询会话列表 API
 */
export const queryChatPageAPI = async (keyword?: string) => {
    const url = keyword ? `/api/v1/conversations?keyword=${encodeURIComponent(keyword)}` : `/api/v1/conversations`;
    const options = {
        method: "GET",
    }
    const response: ApiResponse<ChatRecord[]> = await clientFetcher(url, options);
    return response;
}


/**
 * 重命名会话 API
 */
export const saveChatAPI = async (conversationId: string, name: string) => {
    const url = `/api/v1/conversations/${conversationId}/name`;
    const options = {
        method: "POST",
        body: JSON.stringify({ name }),
    }
    const response: ApiResponse<ChatRecord> = await clientFetcher(url, options);
    return response;
}


/**
 * 删除会话 API
 */
export const deleteChatAPI = async (conversationId: string) => {
    const url = `/api/v1/conversations/${conversationId}`;
    const options = {
        method: "DELETE",
    }
    const response: ApiResponse<{ result: string }> = await clientFetcher(url, options);
    return response;
}


/**
 * 查询当前会话消息列表
 */
export const queryMessageListAPI = async (conversationId: string, limit: number = 20, firstId?: string) => {
    let url = `/api/v1/chat/messages?conversation_id=${conversationId}&limit=${limit}`;
    if (firstId) {
        url += `&first_id=${firstId}`;
    }
    const options = {
        method: "GET",
    }
    const response: ApiResponse<{
        limit: number;
        has_more: boolean;
        data: MessageVO[];
    }> = await clientFetcher(url, options);
    return response;
}


/**
 * 停止对话流 API
 */
export const stopChatAPI = async (requestId: string) => {
    const url = `/api/v1/chat/${requestId}/stop`;
    const options = {
        method: "POST",
    }
    const response: ApiResponse<{ result: string }> = await clientFetcher(url, options);
    return response;
}




/**
 * 知识库
 */
export interface KnowledgeBase {
    id: string;
    name: string;
}

/**
 * 查询知识库列表 API
 */
export const queryKnowledgeBaseListAPI = async () => {
    const url = `/api/v1/datasets`;
    const options = {
        method: "GET",
    }
    const response: ApiResponse<{
        page: number;
        page_size: number;
        total: number;
        has_more: boolean;
        data: KnowledgeBase[];
    }> = await clientFetcher(url, options);
    return response;
}

/**
 * 同步知识库 API
 */
export const syncDatasetsAPI = async () => {
    const url = `/api/v1/datasets/sync`;
    const options = {
        method: "POST",
    }
    const response: ApiResponse<{
        synced_count: number;
    }> = await clientFetcher(url, options);
    return response;
}
