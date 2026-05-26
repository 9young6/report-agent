import { labelStyle, inputBase, inputStyle } from '../configPanelStyles';
import { FILLER_TYPES } from '../../../utils/placeholderRegistry';

const accentColor = FILLER_TYPES.rag.color;

function RAGForm({ config, onChange }) {
  return (
    <div className="space-y-3">
      <div>
        <label style={labelStyle}>知识库 / Dataset ID</label>
        <input
          type="text"
          value={config.dataset_id || ''}
          onChange={(e) => onChange({ dataset_id: e.target.value })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          placeholder="financial_reports"
        />
        <p className="text-[10px] mt-1" style={{ color: '#4A4A4E' }}>
          RAGFlow 中的知识库 ID，在全局设置中配置 RAGFlow 服务地址
        </p>
      </div>

      <div>
        <label style={labelStyle}>检索查询</label>
        <input
          type="text"
          value={config.query || ''}
          onChange={(e) => onChange({ query: e.target.value })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          placeholder="近三年营收情况"
        />
      </div>

      <div>
        <label style={labelStyle}>Top K（返回条数）</label>
        <input
          type="number"
          value={config.top_k || 5}
          onChange={(e) => onChange({ top_k: parseInt(e.target.value) || 5 })}
          className={inputBase}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
        />
      </div>

      <div>
        <label style={labelStyle}>后处理 Prompt（可选）</label>
        <textarea
          value={config.post_process?.system_prompt || ''}
          onChange={(e) => onChange({
            post_process: { ...(config.post_process || {}), system_prompt: e.target.value }
          })}
          rows={3}
          className={`${inputBase} resize-y`}
          style={inputStyle}
          onFocus={(e) => e.currentTarget.style.borderColor = accentColor}
          onBlur={(e) => e.currentTarget.style.borderColor = '#2A2A2E'}
          placeholder="根据以下检索结果，用正式报告语言总结..."
        />
        <p className="text-[10px] mt-1" style={{ color: '#4A4A4E' }}>
          检索结果会作为上下文，用此 prompt 让 LLM 润色后输出
        </p>
      </div>
    </div>
  );
}

export default RAGForm;
