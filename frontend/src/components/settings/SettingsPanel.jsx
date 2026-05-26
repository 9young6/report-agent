import { useState } from 'react';
import { X, Settings, Database, Globe, FileOutput, RotateCcw } from 'lucide-react';

const sectionTitleStyle = {
  fontSize: '10px',
  fontWeight: 500,
  textTransform: 'uppercase',
  letterSpacing: '0.15em',
  color: '#6B6B70',
  marginBottom: '12px',
  fontFamily: "'JetBrains Mono', monospace",
};

const labelStyle = {
  display: 'block',
  fontSize: '10px',
  fontWeight: 500,
  textTransform: 'uppercase',
  letterSpacing: '0.1em',
  color: '#6B6B70',
  marginBottom: '4px',
  fontFamily: "'JetBrains Mono', monospace",
};

const inputBase = "w-full px-2 py-1.5 text-xs focus:outline-none transition-colors";
const inputStyle = {
  backgroundColor: '#0C0C0E',
  border: '1px solid #2A2A2E',
  color: '#E8E6E1',
  fontFamily: "'JetBrains Mono', monospace",
};

function SettingsPanel({ config, onUpdateServices, onUpdateMode, onUpdateOutput, onReset, onClose }) {
  const [activeTab, setActiveTab] = useState('services');

  const tabs = [
    { key: 'services', label: '服务连接', icon: Globe },
    { key: 'mode', label: '运行模式', icon: Database },
    { key: 'output', label: '输出设置', icon: FileOutput },
  ];

  return (
    <div className="h-full flex flex-col" style={{ backgroundColor: '#141416' }}>
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-2 shrink-0" style={{ borderBottom: '1px solid #2A2A2E' }}>
        <div className="flex items-center gap-2">
          <Settings size={13} style={{ color: '#D4A843' }} />
          <span className="text-xs font-medium" style={{ color: '#E8E6E1', fontFamily: "'JetBrains Mono', monospace" }}>
            全局设置
          </span>
        </div>
        <button
          onClick={onClose}
          className="p-1 transition-colors"
          style={{ color: '#6B6B70' }}
          onMouseEnter={(e) => e.currentTarget.style.color = '#E8E6E1'}
          onMouseLeave={(e) => e.currentTarget.style.color = '#6B6B70'}
        >
          <X size={13} />
        </button>
      </div>

      {/* Tabs */}
      <div className="flex shrink-0" style={{ borderBottom: '1px solid #2A2A2E' }}>
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className="flex-1 flex items-center justify-center gap-1.5 py-2 text-[10px] transition-colors"
              style={{
                color: isActive ? '#E8E6E1' : '#6B6B70',
                backgroundColor: isActive ? '#1A1A1D' : 'transparent',
                borderBottom: isActive ? '1px solid #D4A843' : '1px solid transparent',
                fontFamily: "'JetBrains Mono', monospace",
                fontWeight: isActive ? 500 : 400,
              }}
            >
              <Icon size={11} />
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto px-3 py-4">
        {activeTab === 'services' && (
          <div className="space-y-4">
            <div>
              <div style={sectionTitleStyle}>RAGFlow</div>
              <div className="space-y-2">
                <div>
                  <label style={labelStyle}>Endpoint</label>
                  <input
                    type="text"
                    value={config.services.ragflow_endpoint}
                    onChange={(e) => onUpdateServices({ ragflow_endpoint: e.target.value })}
                    className={inputBase}
                    style={inputStyle}
                    placeholder="http://localhost:9380"
                  />
                </div>
                <div>
                  <label style={labelStyle}>API Key</label>
                  <input
                    type="password"
                    value={config.services.ragflow_api_key}
                    onChange={(e) => onUpdateServices({ ragflow_api_key: e.target.value })}
                    className={inputBase}
                    style={inputStyle}
                    placeholder="sk-xxx"
                  />
                </div>
              </div>
            </div>

            <div>
              <div style={sectionTitleStyle}>LLM</div>
              <div className="space-y-2">
                <div>
                  <label style={labelStyle}>Endpoint</label>
                  <input
                    type="text"
                    value={config.services.llm_endpoint}
                    onChange={(e) => onUpdateServices({ llm_endpoint: e.target.value })}
                    className={inputBase}
                    style={inputStyle}
                    placeholder="http://localhost:8000/v1"
                  />
                </div>
                <div>
                  <label style={labelStyle}>API Key</label>
                  <input
                    type="password"
                    value={config.services.llm_api_key}
                    onChange={(e) => onUpdateServices({ llm_api_key: e.target.value })}
                    className={inputBase}
                    style={inputStyle}
                    placeholder="sk-xxx"
                  />
                </div>
                <div>
                  <label style={labelStyle}>Model</label>
                  <input
                    type="text"
                    value={config.services.llm_model}
                    onChange={(e) => onUpdateServices({ llm_model: e.target.value })}
                    className={inputBase}
                    style={inputStyle}
                    placeholder="qwen-72b"
                  />
                </div>
              </div>
            </div>

            <div>
              <div style={sectionTitleStyle}>图片生成</div>
              <div>
                <label style={labelStyle}>Endpoint</label>
                <input
                  type="text"
                  value={config.services.image_endpoint}
                  onChange={(e) => onUpdateServices({ image_endpoint: e.target.value })}
                  className={inputBase}
                  style={inputStyle}
                  placeholder="http://localhost:8000/v1"
                />
              </div>
            </div>
          </div>
        )}

        {activeTab === 'mode' && (
          <div className="space-y-4">
            <div>
              <div style={sectionTitleStyle}>运行模式</div>
              <div
                className="flex items-center justify-between px-3 py-2 cursor-pointer transition-colors"
                style={{
                  backgroundColor: config.mode.mock_mode ? 'rgba(212, 168, 67, 0.06)' : 'transparent',
                  border: '1px solid #2A2A2E',
                }}
                onClick={() => onUpdateMode({ mock_mode: !config.mode.mock_mode })}
              >
                <div>
                  <div className="text-xs" style={{ color: '#E8E6E1' }}>Mock 模式</div>
                  <div className="text-[10px] mt-0.5" style={{ color: '#4A4A4E' }}>
                    不依赖外部服务，使用模拟数据运行
                  </div>
                </div>
                <div
                  className="w-8 h-4 transition-colors relative"
                  style={{
                    backgroundColor: config.mode.mock_mode ? '#D4A843' : '#2A2A2E',
                  }}
                >
                  <div
                    className="absolute top-px w-3.5 h-3 transition-all"
                    style={{
                      backgroundColor: '#E8E6E1',
                      left: config.mode.mock_mode ? '18px' : '2px',
                    }}
                  />
                </div>
              </div>
            </div>

            <div className="text-[10px]" style={{ color: '#4A4A4E' }}>
              Mock 模式下，所有外部调用（RAG、LLM、图片生成）都返回预设的模拟数据，适合无网络环境测试。
            </div>
          </div>
        )}

        {activeTab === 'output' && (
          <div className="space-y-4">
            <div>
              <div style={sectionTitleStyle}>输出选项</div>
              <div className="space-y-2">
                <div>
                  <label style={labelStyle}>默认输出目录</label>
                  <input
                    type="text"
                    value={config.output.default_output_dir}
                    onChange={(e) => onUpdateOutput({ default_output_dir: e.target.value })}
                    className={inputBase}
                    style={inputStyle}
                    placeholder="."
                  />
                </div>
                <div>
                  <label style={labelStyle}>字体名称</label>
                  <input
                    type="text"
                    value={config.output.font_name}
                    onChange={(e) => onUpdateOutput({ font_name: e.target.value })}
                    className={inputBase}
                    style={inputStyle}
                    placeholder="SimSun"
                  />
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Reset */}
        <div className="mt-6 pt-4" style={{ borderTop: '1px solid #2A2A2E' }}>
          <button
            onClick={onReset}
            className="flex items-center gap-1.5 text-[10px] transition-colors"
            style={{ color: '#6B6B70', fontFamily: "'JetBrains Mono', monospace" }}
            onMouseEnter={(e) => e.currentTarget.style.color = '#FB7185'}
            onMouseLeave={(e) => e.currentTarget.style.color = '#6B6B70'}
          >
            <RotateCcw size={11} />
            重置为默认配置
          </button>
        </div>
      </div>
    </div>
  );
}

export default SettingsPanel;
