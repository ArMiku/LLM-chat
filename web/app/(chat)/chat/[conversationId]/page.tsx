'use client';

import React from 'react';
import dynamic from 'next/dynamic';
import { useParams } from 'next/navigation';

const ChatPage = dynamic(() => import('../chat'), {
    ssr: false,
});

const ConversationPage = () => {
    const params = useParams();
    const conversationId = params.conversationId as string;

    return <ChatPage conversationId={conversationId} />;
};

export default ConversationPage;
