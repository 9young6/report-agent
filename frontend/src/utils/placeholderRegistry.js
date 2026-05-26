/** Filler type metadata: labels, colors, default configs */
export const FILLER_TYPES = {
  llm: {
    label: 'LLM 生成',
    color: '#6BB5FF',
    description: '使用大语言模型生成文本内容',
    defaultConfig: { type: 'llm', prompt: '', system_prompt: '' },
  },
  rag: {
    label: 'RAG 检索',
    color: '#B794F6',
    description: '从 RAGFlow 知识库检索相关内容',
    defaultConfig: { type: 'rag', query: '', dataset_id: '', top_k: 5 },
  },
  calc: {
    label: '数值计算',
    color: '#D4A843',
    description: '执行安全的数学或 pandas 表达式计算',
    defaultConfig: { type: 'calc', expression: '', source: '' },
  },
  table: {
    label: '数据表格',
    color: '#4ADE80',
    description: '将 CSV/Excel/SQL 数据渲染为 Markdown 表格',
    defaultConfig: { type: 'table', source: '', max_rows: 100 },
  },
  db: {
    label: '数据库查询',
    color: '#FB7185',
    description: '执行只读 SQL 查询并返回结果',
    defaultConfig: { type: 'db', connection_string: '', query: '', output_format: 'markdown' },
  },
  image: {
    label: '图片',
    color: '#22D3EE',
    description: '下载或生成图片插入报告',
    defaultConfig: { type: 'image', source: '', alt: '' },
  },
};

export const TYPE_KEYS = Object.keys(FILLER_TYPES);

/** Get CSS class name for a placeholder based on its filler type */
export function getPlaceholderClass(type) {
  if (!type || !FILLER_TYPES[type]) return 'placeholder-pill-unconfigured';
  return `placeholder-pill-${type}`;
}

/** Get color hex for a filler type */
export function getPlaceholderColor(type) {
  return FILLER_TYPES[type]?.color || '#4A4A4E';
}

/** Preset placeholder templates for the palette */
export const PRESET_TEMPLATES = [
  { name: 'summary', type: 'llm', description: '内容摘要' },
  { name: 'data_table', type: 'table', description: '数据表格' },
  { name: 'calc_result', type: 'calc', description: '计算结果' },
  { name: 'rag_context', type: 'rag', description: '检索上下文' },
  { name: 'chart_image', type: 'image', description: '图表图片' },
  { name: 'db_query', type: 'db', description: '数据库查询' },
];
