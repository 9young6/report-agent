import { useState } from 'react';
import { labelStyle, inputBase, inputStyle } from '../configPanelStyles';
import { FILLER_TYPES } from '../../../utils/placeholderRegistry';

const accentColor = FILLER_TYPES.image.color;

function ImageForm({ config, onChange }) {
  const [mode, setMode] = useState(config.source ? 'url' : 'prompt');

  return (
    <div className="space-y-3">
      <div>
        <label style={labelStyle}>图片来源</label>
        <div className="flex gap-1">
          {[
            { key: 'url', label: 'URL / 本地路径' },
            { key: 'prompt', label: 'AI 生成' },
          ].map((tab) => (
            <button
              key={tab.key}
              onClick={() => {
                setMode(tab.key);
                if (tab.key === 'url') {
                  onChange({ source: config.source || '', prompt: undefined });
                } else {
                  onChange({ prompt: config.prompt || '', source: undefined });
                }
              }}
              className="flex-1 py-1 text-[10px] transition-colors"
              style={{
                backgroundColor: mode === tab.key ? accentColor : '#1A1A1D',
                color: mode === tab.key ? '#0C0C0E' : '#6B6B70',
                border: '1px solid #2A2A2E',
                fontFamily: "'JetBrains Mono', monospace",
                fontWeight: mode === tab.key ? 500 : 400,
              }}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {mode === 'url' && (
        <div>
          <label style={labelStyle}>图片 URL 或本地路径</label>
          <input
            type="text"
            value={config.source || ''}
            onChange={(e) => onChange({ source: e.target.value })}
            className={inputBase}
            style={inputStyle}
            onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
            onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
            placeholder="https://example.com/chart.png 或 ./images/chart.png"
          />
        </div>
      )}

      {mode === 'prompt' && (
        <>
          <div>
            <label style={labelStyle}>生成提示词</label>
            <textarea
              value={config.prompt || ''}
              onChange={(e) => onChange({ prompt: e.target.value })}
              rows={3}
              className={`${inputBase} resize-y`}
              style={inputStyle}
              onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
              onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
              placeholder="描述要生成的图片内容..."
            />
          </div>
          <div>
            <label style={labelStyle}>输出目录</label>
            <input
              type="text"
              value={config.output_dir || '.'}
              onChange={(e) => onChange({ output_dir: e.target.value })}
              className={inputBase}
              style={inputStyle}
              onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
              onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
            />
          </div>
        </>
      )}

      <div>
        <label style={labelStyle}>替代文本（alt）</label>
        <input
          type="text"
          value={config.alt || ''}
          onChange={(e) => onChange({ alt: e.target.value })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          placeholder="图表描述"
        />
      </div>

      <div>
        <label style={labelStyle}>宽度（英寸或像素）</label>
        <input
          type="text"
          value={config.width || ''}
          onChange={(e) => onChange({ width: e.target.value })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          placeholder="5.0"
        />
      </div>
    </div>
  );
}

export default ImageForm;
