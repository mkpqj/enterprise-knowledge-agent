import React from 'react';
import { Select } from 'antd';

interface AgentSelectorProps {
  value: string;
  onChange: (value: string) => void;
}

const AgentSelector: React.FC<AgentSelectorProps> = ({ value, onChange }) => {
  return (
    <Select
      value={value}
      className="ml-2 mr-5 w-44"
      onChange={onChange}
      options={[
        { value: "oa-assistant", label: "企业知识库助手" },
        { value: "multi-agent-supervisor", label: "多智能体助手" },
      ]}
    />
  );
};

export default AgentSelector;
