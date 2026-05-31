"use client";

import React, { useMemo, useState } from "react";
import { Alert, Card, Tabs, Tag, Upload, message } from "antd";
import type { UploadProps } from "antd";
import { InboxOutlined } from "@ant-design/icons";

const { Dragger } = Upload;

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

type ImportMode = "employees" | "knowledge";

interface ImportResult {
  message: string;
  type: string;
  file_name: string;
  stored_path: string;
  total_rows?: number;
  created?: number;
  updated?: number;
  failed?: number;
  errors?: Array<{ row: number; reason: string }>;
  documents?: number;
  chunks?: number;
  collection?: string;
}

const modeMeta: Record<
  ImportMode,
  {
    title: string;
    description: string;
    endpoint: string;
    accept: string;
    tips: string[];
  }
> = {
  employees: {
    title: "员工资料导入",
    description: "支持上传 CSV、XLSX 或 JSON，按工号或 ID 自动新增或更新员工资料。",
    endpoint: "/import/employees",
    accept: ".csv,.xlsx,.json",
    tips: [
      "建议字段包含 employee_no、name、position、phone、email、entry_date。",
      "也支持中文列名，例如 员工编号、姓名、职位、手机号、入职日期。",
      "同一工号已存在时会更新原记录，不会重复新增。",
    ],
  },
  knowledge: {
    title: "知识文档入库",
    description: "支持上传 PDF、Markdown 或 TXT，系统会自动切片并写入企业知识库。",
    endpoint: "/import/knowledge",
    accept: ".pdf,.md,.txt",
    tips: [
      "适合上传制度手册、FAQ、流程说明、操作文档等资料。",
      "上传后会自动切片并写入 handbook 集合，聊天助手即可检索到新内容。",
      "知识库导入依赖 embedding 配置，未配置时会直接返回提示。",
    ],
  },
};

const formatError = async (response: Response) => {
  try {
    const payload = await response.json();
    return payload.detail || "上传失败";
  } catch {
    return `上传失败: ${response.status}`;
  }
};

const DocumentImportPanel: React.FC = () => {
  const [activeMode, setActiveMode] = useState<ImportMode>("employees");
  const [uploadingMode, setUploadingMode] = useState<ImportMode | null>(null);
  const [result, setResult] = useState<ImportResult | null>(null);
  const currentMeta = useMemo(() => modeMeta[activeMode], [activeMode]);

  const uploadProps = (mode: ImportMode): UploadProps => ({
    accept: modeMeta[mode].accept,
    showUploadList: false,
    multiple: false,
    disabled: uploadingMode !== null,
    customRequest: async ({ file, onSuccess, onError }) => {
      const formData = new FormData();
      formData.append("file", file as File);
      setUploadingMode(mode);
      setResult(null);

      try {
        const response = await fetch(`${API_BASE_URL}${modeMeta[mode].endpoint}`, {
          method: "POST",
          body: formData,
        });
        if (!response.ok) {
          throw new Error(await formatError(response));
        }
        const payload = (await response.json()) as ImportResult;
        setResult(payload);
        message.success(payload.message);
        onSuccess?.(payload);
      } catch (error) {
        const errorMessage =
          error instanceof Error ? error.message : "上传失败，请稍后重试";
        message.error(errorMessage);
        onError?.(new Error(errorMessage));
      } finally {
        setUploadingMode(null);
      }
    },
  });

  return (
    <Card className="h-full w-full overflow-hidden">
      <div className="mb-5 min-w-0">
        <div className="text-sm font-semibold text-cyan-700">Import Center</div>
        <div className="mt-2 break-words text-2xl font-semibold text-slate-900">
          文档入库中心
        </div>
        <div className="mt-2 break-words text-sm leading-6 text-slate-600">
          通过上传文档快速补充员工资料或扩展企业知识库，上传完成后即可在对话中查询或检索。
        </div>
      </div>

      <Tabs
        activeKey={activeMode}
        onChange={(key) => {
          setActiveMode(key as ImportMode);
          setResult(null);
        }}
        items={[
          { key: "employees", label: "员工资料" },
          { key: "knowledge", label: "知识库文档" },
        ]}
      />

      <div className="min-w-0 rounded-2xl border border-slate-200 bg-white p-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0 flex-1">
            <div className="break-words text-base font-semibold text-slate-900">
              {currentMeta.title}
            </div>
            <div className="mt-1 break-words text-sm leading-6 text-slate-600">
              {currentMeta.description}
            </div>
          </div>
          <Tag className="shrink-0" color={activeMode === "employees" ? "cyan" : "gold"}>
            {activeMode === "employees" ? "结构化导入" : "RAG 入库"}
          </Tag>
        </div>

        <div className="mt-4 min-w-0">
          <Dragger {...uploadProps(activeMode)}>
            <p className="ant-upload-drag-icon">
              <InboxOutlined className="!text-cyan-600" />
            </p>
            <p className="break-words text-base font-medium text-slate-800">
              拖拽文件到这里，或点击选择文件
            </p>
            <p className="break-all text-sm text-slate-500">
              当前支持 {currentMeta.accept.replaceAll(".", "").replaceAll(",", " / ")}
            </p>
          </Dragger>
        </div>

        <div className="mt-4 flex flex-wrap gap-2 overflow-hidden">
          {currentMeta.tips.map((tip) => (
            <Tag key={tip} className="!m-0 max-w-full whitespace-normal break-all">
              {tip}
            </Tag>
          ))}
        </div>
      </div>

      {result && (
        <div className="mt-5 space-y-3">
          <Alert
            type="success"
            showIcon
            message={result.message}
            description={
              activeMode === "employees"
                ? `文件 ${result.file_name} 已处理，共 ${result.total_rows ?? 0} 行，新增 ${result.created ?? 0} 条，更新 ${result.updated ?? 0} 条。`
                : `文件 ${result.file_name} 已入库，共解析 ${result.documents ?? 0} 个文档单元，生成 ${result.chunks ?? 0} 个切片。`
            }
          />
        </div>
      )}
    </Card>
  );
};

export default DocumentImportPanel;
