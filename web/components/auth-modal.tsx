'use client';

import React, { useState } from 'react';
import { Modal, Tabs, Form, Input, Button, message } from 'antd';
import { UserOutlined, LockOutlined, MailOutlined } from '@ant-design/icons';
import { useAuth } from './provider/auth-provider';
import { registerAPI } from '../apis/user-api';

interface AuthModalProps {
    open: boolean;
    onCancel: () => void;
}

type TabType = 'login' | 'register';

export const AuthModal: React.FC<AuthModalProps> = ({ open, onCancel }) => {
    const [activeTab, setActiveTab] = useState<TabType>('login');
    const [loading, setLoading] = useState(false);
    const { login } = useAuth();
    const [loginForm] = Form.useForm();
    const [registerForm] = Form.useForm();

    const handleLogin = async (values: { email: string; password: string }) => {
        setLoading(true);
        try {
            const user = await login(values.email, values.password);
            if (user) {
                message.success('登录成功');
                onCancel();
                loginForm.resetFields();
            } else {
                message.error('登录失败，请检查邮箱和密码');
            }
        } catch (error) {
            message.error('登录失败');
        } finally {
            setLoading(false);
        }
    };

    const handleRegister = async (values: { username: string; email: string; password: string }) => {
        setLoading(true);
        try {
            const resp = await registerAPI(values);
            if (resp.code === 200) {
                message.success('注册成功，请登录');
                setActiveTab('login');
                registerForm.resetFields();
            } else {
                message.error(resp.message || '注册失败');
            }
        } catch (error) {
            message.error('注册失败');
        } finally {
            setLoading(false);
        }
    };

    const handleCancel = () => {
        loginForm.resetFields();
        registerForm.resetFields();
        onCancel();
    };

    return (
        <Modal
            title="欢迎使用 Knowledge-base Chat"
            open={open}
            onCancel={handleCancel}
            footer={null}
            width={400}
            centered
        >
            <Tabs
                activeKey={activeTab}
                onChange={(key) => setActiveTab(key as TabType)}
                items={[
                    {
                        key: 'login',
                        label: '登录',
                        children: (
                            <Form
                                form={loginForm}
                                onFinish={handleLogin}
                                layout="vertical"
                                autoComplete="off"
                            >
                                <Form.Item
                                    name="email"
                                    rules={[
                                        { required: true, message: '请输入邮箱' },
                                        { type: 'email', message: '请输入有效的邮箱地址' }
                                    ]}
                                >
                                    <Input
                                        prefix={<MailOutlined />}
                                        placeholder="邮箱"
                                        size="large"
                                    />
                                </Form.Item>
                                <Form.Item
                                    name="password"
                                    rules={[
                                        { required: true, message: '请输入密码' },
                                        { max: 18, message: '密码最多18位' }
                                    ]}
                                >
                                    <Input.Password
                                        prefix={<LockOutlined />}
                                        placeholder="密码"
                                        size="large"
                                        maxLength={18}
                                    />
                                </Form.Item>
                                <Form.Item>
                                    <Button
                                        type="primary"
                                        htmlType="submit"
                                        loading={loading}
                                        block
                                        size="large"
                                    >
                                        登录
                                    </Button>
                                </Form.Item>
                            </Form>
                        ),
                    },
                    {
                        key: 'register',
                        label: '注册',
                        children: (
                            <Form
                                form={registerForm}
                                onFinish={handleRegister}
                                layout="vertical"
                                autoComplete="off"
                            >
                                <Form.Item
                                    name="username"
                                    rules={[{ required: true, message: '请输入用户名' }]}
                                >
                                    <Input
                                        prefix={<UserOutlined />}
                                        placeholder="用户名"
                                        size="large"
                                    />
                                </Form.Item>
                                <Form.Item
                                    name="email"
                                    rules={[
                                        { required: true, message: '请输入邮箱' },
                                        { type: 'email', message: '请输入有效的邮箱地址' }
                                    ]}
                                >
                                    <Input
                                        prefix={<MailOutlined />}
                                        placeholder="邮箱"
                                        size="large"
                                    />
                                </Form.Item>
                                <Form.Item
                                    name="password"
                                    rules={[
                                        { required: true, message: '请输入密码' },
                                        { min: 6, message: '密码至少6位' },
                                        { max: 18, message: '密码最多18位' },
                                        { 
                                            pattern: /^(?=.*[a-zA-Z])(?=.*\d).+$/, 
                                            message: '密码必须包含字母和数字' 
                                        }
                                    ]}
                                >
                                    <Input.Password
                                        prefix={<LockOutlined />}
                                        placeholder="密码（6-18位，含字母和数字）"
                                        size="large"
                                        maxLength={18}
                                    />
                                </Form.Item>
                                <Form.Item>
                                    <Button
                                        type="primary"
                                        htmlType="submit"
                                        loading={loading}
                                        block
                                        size="large"
                                    >
                                        注册
                                    </Button>
                                </Form.Item>
                            </Form>
                        ),
                    },
                ]}
            />
        </Modal>
    );
};
