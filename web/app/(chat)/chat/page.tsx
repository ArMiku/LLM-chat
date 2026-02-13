'use client';

import React from 'react';
import dynamic from 'next/dynamic';

const ChatPage = dynamic(() => import('./chat'), {
    ssr: false,
});

const ChatHome = () => {
    // 不传递 conversationId，表示新对话
    return <ChatPage />;
};

export default ChatHome;