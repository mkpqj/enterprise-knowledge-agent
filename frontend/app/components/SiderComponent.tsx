import React from 'react';
import { Layout, Menu } from 'antd';
import NewChatButton from './NewChatButton';
import { useLayoutContext } from '../layout-context'

interface SiderComponentProps {
  collapsed: boolean;
  onCollapse: (collapsed: boolean) => void;
  sessions: Array<{ threadId: string; name: string; lastUpdated: number }>;
  handleDeleteSession: (threadId: string) => void;
  handlerNewChat: () => void;
  items: Array<{ key: string; label: React.ReactNode }>;
  onSelectSession: (key: string) => void;
}

const { Sider } = Layout;

const SiderComponent: React.FC<SiderComponentProps> = ({
  collapsed,
  onCollapse,
  handlerNewChat,
  items,
  onSelectSession
}) => {
  const { currentThreadId } = useLayoutContext()

  return (
    <Sider
      collapsible
      collapsed={collapsed}
      onCollapse={onCollapse}
      width={200}
      className="h-screen shrink-0 overflow-hidden"
    >
      <div className="flex h-full min-h-0 flex-col">
        {!collapsed && (
          <div className="logo flex h-16 shrink-0 items-center justify-center text-lg text-white">
            企业知识库助手
          </div>
        )}
        <div className="shrink-0">
          <NewChatButton collapsed={collapsed} onClick={handlerNewChat} />
        </div>
        {!collapsed && (
          <Menu
            theme="dark"
            className="min-h-0 flex-1 overflow-y-auto"
            defaultSelectedKeys={[currentThreadId]}
            selectedKeys={[currentThreadId]}
            mode="inline"
            items={items}
            onSelect={({ key }) => {
              onSelectSession(key);
            }}
          />
        )}
      </div>
    </Sider>
  );
};

export default SiderComponent;
