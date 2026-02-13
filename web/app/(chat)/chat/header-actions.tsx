import React from 'react';
import {HeaderViewProps} from "@ant-design/pro-layout/es/components/Header";
import {Button} from "antd";
import {MoonFilled, SunOutlined} from "@ant-design/icons";
import {useTheme} from "../../../components/provider/theme-provider";

type HeaderActions = {
    headerProps: HeaderViewProps,
}

const HeaderActions = (props: HeaderActions) => {
    if (props.headerProps.isMobile) return [];

    const {isDark, toggleTheme} = useTheme();

    return [
        /* 亮暗模式切换 */
        <Button
            key='dark'
            type='text'
            shape='circle'
            onClick={toggleTheme}
        >
            {isDark() ?
                <MoonFilled style={{fontSize: '18px'}}/>
                : <SunOutlined style={{fontSize: '18px'}}/>
            }
        </Button>,
    ];
};

export default HeaderActions;