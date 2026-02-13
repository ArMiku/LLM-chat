"use client";

import React, {useEffect, useRef, useState, useCallback, useMemo} from 'react';
import {useImmer} from 'use-immer';
import {
    Bubble,
    Conversations,
    ConversationsProps,
    Sender,
    useXAgent,
    useXChat,
    XProvider,
    XRequest
} from "@ant-design/x";
import {
    Button, GetProp, Space,
    message,
    Tooltip, theme,
    ThemeConfig, Flex,
    Modal, Input, Typography,
    type AvatarProps,
    Checkbox,
} from "antd";
import {
    CopyOutlined, DeleteOutlined, DislikeFilled,
    DislikeOutlined, DownOutlined, EditOutlined,
    GlobalOutlined, LikeFilled, LikeOutlined,
    NodeIndexOutlined, PaperClipOutlined,
    PlusOutlined, UpOutlined, UserOutlined,
    DatabaseOutlined,
} from "@ant-design/icons";
import {BubbleDataType} from "@ant-design/x/es/bubble/BubbleList";
import zhCN from "antd/locale/zh_CN";
import '@ant-design/v5-patch-for-react-19'; // 兼容 React19
import {writeText} from "clipboard-polyfill";
import {ProLayout} from "@ant-design/pro-layout";
import type {ProTokenType} from "@ant-design/pro-provider";
import {SiderMenuProps} from "@ant-design/pro-layout/es/components/SiderMenu/SiderMenu";
import type {HeaderViewProps} from "@ant-design/pro-layout/es/components/Header";
import {Conversation} from "@ant-design/x/es/conversations";
import {MessageInfo} from "@ant-design/x/es/use-x-chat";

// Local components
import MarkdownRender from "./markdown-render";
import InitWelcome from "./init-welcome";
import Logo from "./logo";
import Footer from "./footer";
import HeaderActions from "./header-actions";
import {DeepSeekIcon, PanelLeftClose, PanelLeftOpen} from "../../../components/Icons";
import AvatarDropdown from "./avatar-dropdown";
import {AuthModal} from "../../../components/auth-modal";

// APIs
import {
    AgentMessage,
    AIAgentMessage,
    deleteChatAPI,
    MessageVO,
    queryChatPageAPI,
    queryMessageListAPI,
    saveChatAPI,
    StreamChatParam,
    KnowledgeBase,
    queryKnowledgeBaseListAPI,
    syncDatasetsAPI,
    ChatRecord,
    stopChatAPI,
} from "../../../apis/chat-api";

// Utils & Providers
import {appConfig} from "../../../utils/appConfig";
import {useTheme} from "../../../components/provider/theme-provider";
import {useAuth, User} from "../../../components/provider/auth-provider";
import type {ProLayoutProps} from "@ant-design/pro-components";
import dynamic from 'next/dynamic';
import Cookies from "js-cookie";
import {COOKIE_USER, KB_AUTO_SYNC_AT_KEY, KB_AUTO_SYNC_USER_KEY} from "../../../utils/constant";
import {useRouter} from "next/navigation";


// 动态导入
/*const ProLayout = dynamic(
    () => import('@ant-design/pro-components').then(mod => mod.ProLayout),
    { ssr: false }
);*/

const defaultConversationsItems: GetProp<ConversationsProps, 'items'> = []


type ChatProps = {
    conversationId?: string;
    defaultConversationItems?: Conversation[];
}

const ChatPage = (props: ChatProps) => {
    // Hooks and state initialization
    const [messageApi, contextHolder] = message.useMessage();
    const {token} = theme.useToken();
    const {isDark} = useTheme();
    const {user, showAuthModal, setShowAuthModal} = useAuth();
    const router = useRouter();

    const [inputTxt, setInputTxt] = useState('');
    const [requestLoading, setRequestLoading] = useState(false);
    const [conversationsItems, setConversationsItems] = useState(props.defaultConversationItems);
    const [activeConversationKey, setActiveConversationKey] = useState(props.conversationId || '');
    const [openSearch, setOpenSearch] = useState(false);
    const [openReasoning, setOpenReasoning] = useState(false);
    const [collapsed, setCollapsed] = useState(false);
    const [messageItems, updateMessageItems] = useImmer<BubbleDataType[]>([]);
    const [knowledgeBaseModalOpen, setKnowledgeBaseModalOpen] = useState(false);
    const [knowledgeBaseList, setKnowledgeBaseList] = useState<KnowledgeBase[]>([]);
    const [selectedKnowledgeBaseIds, setSelectedKnowledgeBaseIds] = useState<string[]>([]);
    const [syncingDatasets, setSyncingDatasets] = useState(false);
    const [isRouteTransitioning, setIsRouteTransitioning] = useState(false);

    const abortControllerRef = useRef<AbortController | null>(null);
    const manualCancelRef = useRef(false);
    const stopNoticeShownRef = useRef(false);
    const requestIdRef = useRef<string | null>(null);  // 存储当前请求的 request_id
    const hasAutoSyncedRef = useRef(false);
    const lastConversationRefreshRef = useRef<string | null>(null);

    // 处理全局错误，抑制 BodyStreamBuffer abort 错误
    useEffect(() => {
        const handleUnhandledRejection = (event: PromiseRejectionEvent) => {
            const reason = event.reason;
            const reasonMessage = typeof reason === 'string'
                ? reason
                : (reason as Error)?.message || '';
            const reasonName = typeof reason === 'object' && reason
                ? (reason as Error).name
                : '';

            if (
                reasonMessage.includes('BodyStreamBuffer') ||
                reasonMessage.includes('cancelled by user') ||
                reasonName === 'AbortError'
            ) {
                console.log('[Chat] Suppressing stream abort error');
                event.preventDefault();
            }
        };

        const handleWindowError = (event: ErrorEvent) => {
            const errorMessage = event.message || '';
            if (errorMessage.includes('BodyStreamBuffer was aborted')) {
                console.log('[Chat] Suppressing window stream abort error');
                event.preventDefault();
            }
        };

        window.addEventListener('unhandledrejection', handleUnhandledRejection);
        window.addEventListener('error', handleWindowError);
        return () => {
            window.removeEventListener('unhandledrejection', handleUnhandledRejection);
            window.removeEventListener('error', handleWindowError);
        };
    }, []);

    const ensureAbortController = useCallback(() => {
        if (!abortControllerRef.current || abortControllerRef.current.signal.aborted) {
            abortControllerRef.current = new AbortController();
        }
        return abortControllerRef.current;
    }, []);

    const showStoppedNotice = useCallback(() => {
        if (stopNoticeShownRef.current) {
            return;
        }
        stopNoticeShownRef.current = true;
        messageApi.warning('你已让系统停止这条回答');
    }, [messageApi]);


    // 主题配置
    const customTheme: ThemeConfig = {
        algorithm: isDark() ? theme.darkAlgorithm : theme.defaultAlgorithm,
        token: {
            colorPrimary: token.colorPrimary,
        }
    }

    // ProLayout Token
    const proLayoutToken: ProTokenType['layout'] = {
        pageContainer: {
            colorBgPageContainer: isDark() ? '' : token.colorBgBase,
            paddingBlockPageContainerContent: 10,  // 上下内距离
            paddingInlinePageContainerContent: 5, // 左右内距离
        },
        sider: {
            paddingInlineLayoutMenu: 2,
        }
    }

    /* 侧边栏触发器 */
    const SidebarTrigger = useMemo(() => (
        <Tooltip title={collapsed ? '打开边栏' : '收起边栏'} placement='right'>
            <Button
                styles={{icon: {color: '#676767'}}}
                type='text'
                icon={collapsed ? <PanelLeftOpen/> : <PanelLeftClose/>}
                onClick={() => setCollapsed(!collapsed)}
            />
        </Tooltip>
    ), [collapsed]);

    // 处理 logo 和标题文字的样式
    const menuHeaderRender = (logo: React.ReactNode, title: React.ReactNode, props?: SiderMenuProps) => {
        return (
            <Flex align='center'>
                {logo}
                {<span
                    className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-cyan-400 to-blue-500">
                    {title}
                </span>}
            </Flex>
        )
    }

    const updateUrlWithoutNavigation = useCallback((conversationId: string) => {
        if (typeof window === 'undefined') {
            return;
        }
        const nextPath = `/chat/${conversationId}`;
        if (window.location.pathname !== nextPath) {
            window.history.replaceState(window.history.state, '', nextPath);
        }
    }, []);

    const handleNewConversation = useCallback((conversationId: string) => {
        if (!conversationId) {
            return;
        }
        if (activeConversationKey === conversationId) {
            return;
        }
        setActiveConversationKey(conversationId);
        updateUrlWithoutNavigation(conversationId);
        if (lastConversationRefreshRef.current !== conversationId) {
            lastConversationRefreshRef.current = conversationId;
            initConversations();
        }
    }, [activeConversationKey, updateUrlWithoutNavigation]);

    // 开启新对话按钮
    const addConversationRender = (props: SiderMenuProps) => {
        return <>
            {props.collapsed ?
                <Tooltip title='开启新对话'>
                    <Button
                        style={{
                            backgroundColor: '#1677ff0f',
                            border: '1px solid #1677ff34',
                            width: ' 35px',
                            margin: '10px -7px',
                        }}
                        type='link'
                        icon={<PlusOutlined/>}
                        onClick={clickAddConversation}
                    />
                </Tooltip>
                :
                <Button
                    style={{
                        backgroundColor: '#1677ff0f',
                        border: '1px solid #1677ff34',
                        borderRadius: '10px',
                        width: 'calc(100% - 25px)',
                        height: '35px',
                        margin: '12px',
                    }}
                    type={'link'}
                    icon={<PlusOutlined/>}
                    onClick={clickAddConversation}
                >
                    开启新对话
                </Button>
            }
        </>
    }

    // 点击添加会话
    const clickAddConversation = () => {
        // 先清空状态
        setActiveConversationKey('');
        setMessages([]);
        // 再跳转到新对话页面
        router.push('/chat');
    }


    /**
     * 初始化会话记录
     */
    const initConversations = async () => {
        if (!user) {
            return;
        }
        
        const resp = await queryChatPageAPI()
        if (resp.data) {
            const initConversationItems: Conversation[] = resp.data.map((item: ChatRecord) => {
                return {
                    key: item.id,
                    label: item.name,
                }
            });
            setConversationsItems(initConversationItems)
            // 不自动跳转到任何会话，让用户手动选择
        }
    }

    /**
     * 选中会话项
     */
    const handleSelectedConversation = (conversationKey: string) => {
        router.push(`/chat/${conversationKey}`);
        setActiveConversationKey(conversationKey);
    }

    /**
     * 保存会话名称
     */
    const saveConversation = async (key: string, label: string) => {
        const resp = await saveChatAPI(key, label)
        if (resp.code == 200) {
            await initConversations()
        } else {
            messageApi.error(resp.message)
        }
    }

    /**
     * 删除会话记录
     */
    const deleteConversation = async (conversationKey: string) => {
        if (conversationKey) {
            const resp = await deleteChatAPI(conversationKey)
            if (resp.code == 200) {
                await initConversations()
            } else {
                messageApi.error(resp.message)
            }
        }
    }

    /**
     * 初始化知识库列表
     */
    const initKnowledgeBaseList = async () => {
        const resp = await queryKnowledgeBaseListAPI();
        if (resp.code === 200 && resp.data) {
            setKnowledgeBaseList(resp.data.data);
        }
    }

    /**
     * 同步知识库
     */
    const handleSyncDatasets = async (silent: boolean = false) => {
        setSyncingDatasets(true);
        try {
            const resp = await syncDatasetsAPI();
            if (resp.code === 200 && resp.data) {
                // 只有非静默模式才显示成功提示
                if (!silent) {
                    messageApi.success(`已同步 ${resp.data.synced_count} 个知识库`);
                }
                // 同步完成后刷新知识库列表
                await initKnowledgeBaseList();
            } else {
                messageApi.error(resp.message || '同步失败');
            }
        } catch (error) {
            messageApi.error('同步失败，请重试');
        } finally {
            setSyncingDatasets(false);
        }
    }

    /**
     * 打开知识库选择对话框
     */
    const handleOpenKnowledgeBaseModal = () => {
        // 检查登录状态
        if (!user) {
            setShowAuthModal(true);
            messageApi.warning('请先登录');
            return;
        }

        setKnowledgeBaseModalOpen(true);
        // 打开对话框时才加载知识库列表
        initKnowledgeBaseList();
    }


    // 会话编辑
    const menuConfig: ConversationsProps['menu'] = (conversation) => ({
        items: [
            {
                label: '重命名',
                key: 'rename',
                icon: <EditOutlined/>,
            },
            {
                label: '删除',
                key: 'delete',
                icon: <DeleteOutlined/>,
                danger: true,
            },
        ],
        onClick: (menuInfo) => {
            menuInfo.domEvent.stopPropagation();
            let newLabel = '';
            // 重命名会话
            if (menuInfo.key === 'rename') {
                Modal.confirm({
                    title: '重命名会话',
                    content: (
                        <Input
                            placeholder="请输入新的会话名称"
                            defaultValue={conversation.label?.toString()}
                            onChange={(e) => {
                                newLabel = e.target.value;
                            }}
                        />
                    ),
                    onOk: async () => {
                        if (newLabel) {
                            await saveConversation(conversation.key, newLabel)
                            messageApi.success('重命名成功');
                        }
                    },
                    onCancel: () => {
                        messageApi.info('取消重命名');
                    },
                });
            }
            // 删除会话
            if (menuInfo.key === 'delete') {
                Modal.confirm({
                    title: '永久删除对话',
                    content: '删除后，该对话不可恢复，确认删除吗？',
                    okType: 'danger',
                    okText: '删除',
                    onOk: async () => {
                        await deleteConversation(conversation.key)
                        messageApi.success('删除成功')
                    }
                });
            }
        },
    });

    // 会话管理列表
    const conversationRender = (props: SiderMenuProps, defaultDom: React.ReactNode) => {
        return <>
            {!props.collapsed &&
                <div className='h-full px-1 overflow-y-auto scrollbar-container'>
                    <Conversations
                        items={conversationsItems}
                        menu={menuConfig}
                        activeKey={activeConversationKey}
                        onActiveChange={handleSelectedConversation}
                    />
                </div>

            }
        </>
    }

    // actionsRender
    const actionsRender = (props: HeaderViewProps) => {
        return <HeaderActions headerProps={props}/>
    }

    /**
     * 用户头像渲染
     */
    const avatarRender: ProLayoutProps['avatarProps'] = user ? {
        icon: (<UserOutlined/>),
        size: 'small',
        title: (<>{user.username}</>),
        render: (avatarProps: AvatarProps, avatarChildren: React.ReactNode) => {
            return (<AvatarDropdown>{avatarChildren}</AvatarDropdown>);
        },
    } : {
        icon: (<UserOutlined/>),
        size: 'small',
        title: '登录',
        render: (avatarProps: AvatarProps, avatarChildren: React.ReactNode) => {
            return (
                <div onClick={() => setShowAuthModal(true)} style={{ cursor: 'pointer' }}>
                    {avatarChildren}
                </div>
            );
        },
    };

    // 模型连接信息
    const xRequest = useMemo(() => XRequest({
        baseURL: `${appConfig.apiBaseUrl}/api/v1/chat/completions`,
        fetch: async (url, options) => {
            // 动态从 cookie 获取最新 token
            let token = '';
            const userCookie = Cookies.get(COOKIE_USER);
            if (userCookie) {
                try {
                    const u: User = JSON.parse(userCookie);
                    token = u.token;
                } catch (e) {
                    console.error('Failed to parse user cookie', e);
                }
            }

            console.log('[xRequest] Sending request:', {
                url,
                hasToken: !!token,
                method: options?.method
            });

            try {
                const controller = ensureAbortController();
                const response = await fetch(url, {
                    ...options,
                    headers: {
                        "Content-Type": "application/json",
                        ...(token ? { "Authorization": `Bearer ${token}` } : {}),
                        ...options?.headers,
                    },
                    signal: controller.signal,
                });
                return response;
            } catch (error) {
                // Suppress BodyStreamBuffer was aborted errors and other abort errors
                if (error instanceof Error) {
                    if (error.name === 'AbortError' || error.message.includes('BodyStreamBuffer')) {
                        console.log('[xRequest] Stream was aborted by client');
                        // Create a minimal error response for graceful handling
                        throw new Error('Stream cancelled by user');
                    }
                }
                throw error;
            }
        }
    }), [ensureAbortController]);

    /**
     * 与大模型交互
     */
    const [agent] = useXAgent<AgentMessage>({
        request: async (info, callbacks) => {
            const {message, messages} = info
            const {onUpdate: onAgentUpdate, onSuccess: onAgentSuccess, onError: onAgentError} = callbacks;

            manualCancelRef.current = false;
            stopNoticeShownRef.current = false;
            ensureAbortController();

            const aiMessage: AIAgentMessage = {
                type: 'ai',
                loading: true,
                chatId: '',
                id: '',
                content: '',
                reasoningContent: '',
            }
            try {
                await xRequest.create<StreamChatParam, any>(
                    {
                        conversation_id: message?.chatId || undefined,
                        query: message?.content || '',
                        model: 'deepseek-chat',
                        response_mode: 'streaming',
                        inputs: {
                            enable_reasoning: message?.openReasoning || false,
                            enable_search: message?.openSearch || false,
                            dataset_ids: message?.knowledgeBaseIds || [],
                        },
                        auto_generate_name: !message?.chatId,
                    },
                    {
                        onUpdate: (chunk) => {
                            const now = new Date().toISOString();
                            console.log(`[${now}] [xRequest] Received chunk:`, chunk);
                            
                            try {
                                setRequestLoading(false);
                                const eventData = JSON.parse(chunk.data);

                            // 从第一个事件中提取 request_id
                            if (eventData.event === 'request_start' && eventData.request_id) {
                                requestIdRef.current = eventData.request_id;
                                console.log(`[${now}] [xRequest] Got request_id:`, requestIdRef.current);
                            }

                            // OpenAI 兼容格式
                            if (eventData.choices && eventData.choices.length > 0) {
                                const delta = eventData.choices[0].delta;
                                
                                console.log(`[${now}] Processing delta:`, delta);
                                
                                // 更新 message_id 和 conversation_id
                                if (eventData.message_id) {
                                    aiMessage.id = eventData.message_id;
                                }
                                if (eventData.conversation_id) {
                                    aiMessage.chatId = eventData.conversation_id;
                                }

                                // 处理内容
                                if (delta.content) {
                                    aiMessage.content += delta.content;
                                    console.log(`[${now}] Updated content length:`, aiMessage.content.length);
                                    onAgentUpdate(aiMessage);
                                }
                                
                                // 处理推理内容
                                if (delta.reasoning) {
                                    aiMessage.reasoningContent += delta.reasoning;
                                    onAgentUpdate(aiMessage);
                                }

                                // 处理完成
                                if (eventData.choices[0].finish_reason === 'stop') {
                                    console.log(`[${now}] Stream finished`);
                                    // 清除 request_id
                                    requestIdRef.current = null;
                                    // 如果是新会话，更新会话列表并跳转
                                    if (!activeConversationKey && eventData.conversation_id) {
                                        handleNewConversation(eventData.conversation_id);
                                    }
                                }
                            }
                            
                                // 处理停止事件
                                if (eventData.event === 'stopped') {
                                    console.log(`[${now}] Stream stopped by server`);
                                    requestIdRef.current = null;
                                    manualCancelRef.current = false;
                                    aiMessage.finishReason = 'stopped_by_user';
                                    onAgentUpdate(aiMessage);
                                    showStoppedNotice();
                                    setRequestLoading(false);
                                }
                            
                                // 处理错误
                                if (eventData.error) {
                                    requestIdRef.current = null;
                                    onAgentError(new Error(eventData.error.message || 'Unknown error'));
                                }
                            } catch (e) {
                                console.error(`[${now}] [xRequest] Parse error:`, e);
                            }
                        },
                        onSuccess: (chunk) => {
                            // 清除 request_id
                            manualCancelRef.current = false;
                            requestIdRef.current = null;
                            if (!activeConversationKey && aiMessage.chatId) {
                                handleNewConversation(aiMessage.chatId);
                            }
                            onAgentSuccess(aiMessage);
                        },
                        onError: (error) => {
                            // 清除 request_id
                            requestIdRef.current = null;
                            if (manualCancelRef.current) {
                                console.log('[Chat] Ignore stream error after manual cancel');
                                manualCancelRef.current = false;
                                setRequestLoading(false);
                                return;
                            }
                            // Handle abort errors gracefully
                            if (error instanceof Error) {
                                if (error.name === 'AbortError' || error.message.includes('cancelled by user') || error.message.includes('BodyStreamBuffer')) {
                                    console.log('[Chat] Stream was cancelled by user');
                                    setRequestLoading(false);
                                    return; // Don't show error message for user-initiated cancellations
                                }
                            }
                            onAgentError(error);
                            setRequestLoading(false);
                        },
                    },
                )
            } catch (error) {
                if (manualCancelRef.current) {
                    manualCancelRef.current = false;
                    setRequestLoading(false);
                    return;
                }
                if (error instanceof Error && (
                    error.name === 'AbortError' ||
                    error.message.includes('BodyStreamBuffer') ||
                    error.message.includes('cancelled by user')
                )) {
                    setRequestLoading(false);
                    return;
                }
                throw error;
            }
        }
    })

    const {onRequest, messages, setMessages} = useXChat({
        agent: agent,
        requestPlaceholder: {
            id: '1',
            type: 'ai',
            content: '请求中...',
        },
        /*defaultMessages: [
            {
                id: 'init',
                status: 'success',
                message: {
                    type: 'ai',
                    id: '11',
                    content: 'Hello, what can I do for you?',
                },
            },
        ],*/
    });


    /**
     * 思考过程
     */
    const MessageHeader = ({message}: { message: AIAgentMessage }) => {
        const [open, setOpen] = useState<boolean>(true)

        return (message.reasoningContent &&
            <Flex vertical>
                <Button
                    style={{
                        width: '130px',
                        marginBottom: '5px',
                        borderRadius: token.borderRadiusLG,
                    }}
                    color="default"
                    variant="filled"
                    onClick={() => setOpen(!open)}
                >
                    <NodeIndexOutlined/>
                    {'深度思考'}
                    {open ? <UpOutlined style={{fontSize: '10px'}}/>
                        : <DownOutlined style={{fontSize: '10px'}}/>}
                </Button>
                {open &&
                    <div className='max-w-[600px] border-l-2 my-2 mr-2 pl-4'>
                        <Typography.Text type='secondary'>
                            {message.reasoningContent}
                        </Typography.Text>

                        {/*<Bubble
                            content={message.reasoningContent}
                            variant='borderless'
                            typing={message.loading && {step: 5, interval: 50}}
                            style={{maxWidth: 600}}
                            messageRender={(content) =>
                                <Typography.Text type='secondary'>
                                    {content}
                                </Typography.Text>
                            }
                        />*/}
                    </div>
                }

            </Flex>
        )
    }

    const MessageFooter = ({message}: { message: AIAgentMessage }) => {
        return <Flex vertical gap={4}>
            {message.finishReason === 'stopped_by_user' && (
                <Typography.Text type='warning'>
                    你已让系统停止这条回答
                </Typography.Text>
            )}
            <Space>
                <Tooltip title='复制'>
                    <Button
                        size={'small'} type={'text'} icon={<CopyOutlined/>}
                        onClick={() => {
                            writeText(message.content);
                            messageApi.success('已复制');
                        }}
                    />
                </Tooltip>
            </Space>
        </Flex>
    }


    /*useEffect(() => {
        if (props.defaultMessages) {
            console.log('init Messages')
            setMessages(props.defaultMessages)
        }
    }, []);*/

    useEffect(() => {
        const finalMessageItems: BubbleDataType[] = messages.length > 0
            ? messages.map((
                {id, message, status}) =>
                ({
                    key: message.id,
                    role: message.type,
                    header: (message.type === 'ai' && <MessageHeader message={message as AIAgentMessage}/>),
                    content: message.content,
                    footer: ((!agent.isRequesting() && message.type === 'ai') &&
                        <MessageFooter message={message as AIAgentMessage}/>
                    ),
                    loading: status === 'loading' && requestLoading,
                    placement: message.type === 'ai' ? 'start' : 'end',
                    variant: message.type === 'ai' ? (message.content ? 'outlined' : 'borderless') : undefined,
                    avatar: message.type === 'ai' ?
                        {
                            icon: <DeepSeekIcon/>,
                            style: {border: '1px solid #c5eaee', backgroundColor: 'white'}
                        } : undefined,
                    // 禁用 typing 效果，因为内容已经是流式接收的
                    typing: false,
                    style: message.type === 'ai' ? {maxWidth: 700} : undefined,
                    messageRender: message.type === 'ai' ?
                        ((content) => (<MarkdownRender content={content}/>)) : undefined,
                }))
            : [{ content: (<InitWelcome handleSubmit={handleSubmitMsg}/>),
                variant: 'borderless' }];
        updateMessageItems(finalMessageItems);
    }, [messages, agent.isRequesting(), requestLoading]);


    /**
     * 查询消息列表
     */
    const queryMessageList = async (conversationKey: string) => {
        if (!conversationKey) {
            return
        }
        const resp = await queryMessageListAPI(conversationKey)
        if (resp.data) {
            const msgs: MessageInfo<AgentMessage>[] = resp.data.data
                .reverse() // 后端返回倒序，需要反转为正序
                .map((item: MessageVO) => ({
                    id: item.id,
                    status: item.role === 'user' ? 'local' : 'success',
                    message: {
                        type: item.role === 'user' ? 'user' : 'ai',
                        id: item.id,
                        content: item.content,
                        reasoningContent: item.reasoning_content,
                        finishReason: item.finish_reason,
                        chatId: item.conversation_id,
                    }
                }))
            setMessages(msgs)
        }
    }

    useEffect(() => {
        if (activeConversationKey && !isRouteTransitioning) {
            queryMessageList(activeConversationKey).then()
        }
        // 路由 transition 完成后清除状态
        if (!activeConversationKey && isRouteTransitioning) {
            setIsRouteTransitioning(false);
        }
    }, [activeConversationKey]);

    // 用户登录后初始化会话列表和同步数据集
    useEffect(() => {
        const run = async () => {
            if (!user) {
                hasAutoSyncedRef.current = false;
                if (typeof window !== 'undefined') {
                    localStorage.removeItem(KB_AUTO_SYNC_USER_KEY);
                    localStorage.removeItem(KB_AUTO_SYNC_AT_KEY);
                }
                return;
            }

            initConversations();

            if (typeof window === 'undefined') {
                return;
            }

            const storedUser = localStorage.getItem(KB_AUTO_SYNC_USER_KEY);
            if (storedUser !== user.username) {
                localStorage.setItem(KB_AUTO_SYNC_USER_KEY, user.username);
                localStorage.removeItem(KB_AUTO_SYNC_AT_KEY);
            }

            const hasSynced = !!localStorage.getItem(KB_AUTO_SYNC_AT_KEY);
            if (!hasSynced && !hasAutoSyncedRef.current) {
                hasAutoSyncedRef.current = true;
                await handleSyncDatasets(true);
                localStorage.setItem(KB_AUTO_SYNC_AT_KEY, new Date().toISOString());
            } else if (hasSynced) {
                hasAutoSyncedRef.current = true;
            }
        };

        run().catch((error) => {
            console.error('Auto sync failed', error);
            hasAutoSyncedRef.current = false;
        });
    }, [user]);

    // 监听 conversationId prop 变化，同步到 activeConversationKey
    useEffect(() => {
        // 如果 URL 中有 conversationId，设置为当前会话
        if (props.conversationId) {
            // 如果是路由切换过程中，更新会话 ID 并加载消息
            if (isRouteTransitioning) {
                setActiveConversationKey(props.conversationId);
                // 延迟加载消息，确保状态已更新
                setTimeout(() => {
                    if (props.conversationId) {
                        queryMessageList(props.conversationId).then(() => {
                            setIsRouteTransitioning(false);
                        });
                    }
                }, 100);
            } else {
                setActiveConversationKey(props.conversationId);
            }
        } else {
            // 如果 URL 是 /chat（没有 conversationId），只有在非 transition 状态下才清空消息
            if (!isRouteTransitioning) {
                setActiveConversationKey('');
                setMessages([]);
            }
        }
    }, [props.conversationId]);


    // 发送消息
    const handleSubmitMsg = async (msg: string) => {
        // 检查登录状态
        if (!user) {
            setShowAuthModal(true);
            messageApi.warning('请先登录');
            return;
        }

        setInputTxt('');
        setRequestLoading(true);

        // 直接发起提问，后端会自动创建会话
        setTimeout(() => {
            onRequest({
                type: 'user',
                id: Date.now().toString(),
                chatId: activeConversationKey || undefined,
                content: msg,
                openReasoning: openReasoning,
                openSearch: openSearch,
                knowledgeBaseIds: selectedKnowledgeBaseIds,
            });
        }, 500)
    }

    /* 自定义发送框底部 */
    const senderFooter = ({components}: any) => {
        const {SendButton, LoadingButton, SpeechButton} = components;

        return (
            <Flex justify='space-between' align='center'>
                <Flex gap='small'>
                    <Tooltip
                        title={openReasoning ? '' : '调用新模型 DeepSeek-R1，解决推理问题'}
                        placement='left'
                    >
                        <Button
                            size='small'
                            shape='round'
                            type={openReasoning ? 'primary' : 'default'}
                            onClick={() => setOpenReasoning(!openReasoning)}
                        >
                            <NodeIndexOutlined/>
                            深度思考
                        </Button>
                    </Tooltip>
                    <Tooltip
                        title={openSearch ? '' : '按需搜索网页'}
                        placement='right'
                    >
                        <Button
                            size='small'
                            shape='round'
                            type={openSearch ? 'primary' : 'default'}
                            onClick={() => setOpenSearch(!openSearch)}
                        >
                            <GlobalOutlined/>
                            联网搜索
                        </Button>
                    </Tooltip>
                    <Tooltip
                        title={selectedKnowledgeBaseIds.length > 0 ? '' : '选择知识库进行对话'}
                        placement='right'
                    >
                        <Button
                            size='small'
                            shape='round'
                            type={selectedKnowledgeBaseIds.length > 0 ? 'primary' : 'default'}
                            onClick={handleOpenKnowledgeBaseModal}
                        >
                            <DatabaseOutlined/>
                            知识库
                            {selectedKnowledgeBaseIds.length > 0 && ` (${selectedKnowledgeBaseIds.length})`}
                        </Button>
                    </Tooltip>
                </Flex>

                <Flex align='center' gap='small'>
                    <Tooltip title={'上传附件'} placement='top'>
                        <Button
                            type='text'
                            icon={<PaperClipOutlined rotate={135} style={{fontSize: '18px', marginTop: '7px'}}/>}
                        />
                    </Tooltip>
                    {
                        !agent.isRequesting() ?
                            (
                                <Tooltip title={inputTxt ? '发送' : '请输入你的问题'}>
                                    <SendButton/>
                                </Tooltip>)
                            : (
                                <Tooltip title='停止'>
                                    <LoadingButton/>
                                </Tooltip>
                            )
                    }
                </Flex>

            </Flex>
        );
    }


    // 停止
    const handleCancel = useCallback(async () => {
        manualCancelRef.current = true;
        setRequestLoading(false);
        showStoppedNotice();

        const currentRequestId = requestIdRef.current;
        requestIdRef.current = null;

        // 先调用后端停止 API
        if (currentRequestId) {
            try {
                console.log(`[Chat] Stopping request:`, currentRequestId);
                await stopChatAPI(currentRequestId);
                console.log(`[Chat] Request stopped successfully`);
            } catch (error) {
                // Suppress error logging for stop API failures
                if (error instanceof Error && error.message.includes('AbortError')) {
                    console.log('[Chat] Stop request was aborted');
                } else {
                    console.debug(`[Chat] Failed to stop request:`, error);
                }
            }
        } else {
            // 没有 request_id 时才进行本地中断兜底
            try {
                abortControllerRef.current?.abort('stop');
            } catch (e) {
                console.debug('[Chat] Abort error suppressed:', e);
            } finally {
                abortControllerRef.current = new AbortController();
            }
        }

    }, [messageApi, showStoppedNotice]);

    // 通过 useEffect 清理函数自动取消未完成的请求：
    useEffect(() => {
        const controller = new AbortController();
        abortControllerRef.current = controller;
        return () => {
            controller.abort('组件卸载，取消请求');
        };
    }, []);

    return (
        <XProvider
            locale={zhCN}
            theme={customTheme}
        >
            {contextHolder}
            
            {/* 登录/注册对话框 */}
            <AuthModal 
                open={showAuthModal} 
                onCancel={() => setShowAuthModal(false)} 
            />
            
            {/* 知识库选择对话框 */}
            <Modal
                title={
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingRight: '40px' }}>
                        <span>选择知识库</span>
                        <Button
                            size="small"
                            loading={syncingDatasets}
                            onClick={() => handleSyncDatasets()}
                            icon={<DatabaseOutlined />}
                        >
                            {syncingDatasets ? '同步中...' : '同步'}
                        </Button>
                    </div>
                }
                open={knowledgeBaseModalOpen}
                onOk={() => setKnowledgeBaseModalOpen(false)}
                onCancel={() => setKnowledgeBaseModalOpen(false)}
                width={500}
            >
                <div className='py-4'>
                    <Checkbox.Group
                        value={selectedKnowledgeBaseIds}
                        onChange={(checkedValues) => setSelectedKnowledgeBaseIds(checkedValues as string[])}
                    >
                        <Flex vertical gap='middle'>
                            {knowledgeBaseList.map((kb) => (
                                <Checkbox key={kb.id} value={kb.id}>
                                    {kb.name}
                                </Checkbox>
                            ))}
                        </Flex>
                    </Checkbox.Group>
                    {knowledgeBaseList.length === 0 && (
                        <Typography.Text type='secondary'>暂无可用知识库</Typography.Text>
                    )}
                </div>
            </Modal>

            <ProLayout
                className='h-lvh'
                token={proLayoutToken}
                pure={false} // 是否删除自带页面
                navTheme={'light'}
                layout={'side'}
                siderWidth={250}
                logo={<Logo/>}
                title={appConfig.appName}
                menuHeaderRender={menuHeaderRender} // Logo Title
                menuExtraRender={addConversationRender} // 开启新对话按钮
                menuContentRender={conversationRender} // 会话管理
                actionsRender={actionsRender}
                avatarProps={avatarRender} // 用户头像
                footerRender={() => (<Footer/>)}  // 页脚

                collapsedButtonRender={false} // 去掉默认侧边栏
                collapsed={collapsed}
                onCollapse={setCollapsed}
            >
                <div className='fixed z-10 h-12 w-12'>
                    {SidebarTrigger}
                </div>

                <Flex
                    vertical
                    gap={'large'}
                    className='w-full'
                    style={{margin: '0px auto', height: '94.5vh'}}
                >
                    {/* 消息列表 */}
                    <div className='h-full w-full px-1 overflow-y-auto scrollbar-container'>
                        <Bubble.List
                            className='max-w-2xl  mx-auto'
                            items={messageItems}
                        />
                    </div>

                        {/* 输入框 */}
                        <Sender
                            className='max-w-2xl mx-auto'
                            style={{marginTop: 'auto', borderRadius: '20px'}}
                            autoSize={{minRows: 2, maxRows: 8}}
                            placeholder='请输入你的问题...'
                            loading={agent.isRequesting()}
                            value={inputTxt}
                            onChange={setInputTxt}
                            onSubmit={handleSubmitMsg}
                            onCancel={handleCancel}
                            actions={false}
                            footer={senderFooter}
                        />
                </Flex>
            </ProLayout>
        </XProvider>
);
};

export default ChatPage;