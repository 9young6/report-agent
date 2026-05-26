import { useState } from 'react';
import { Plus, Bold, Heading1, Heading2, List } from 'lucide-react';

const btnBase = "p-1.5 transition-colors";
const btnInactive = { color: '#6B6B70' };
const btnHover = { color: '#E8E6E1' };
const inputBase = "w-full px-2 py-1 text-sm focus:outline-none";

function Toolbar({ onInsertPlaceholder, onFormat }) {
  const [showInput, setShowInput] = useState(false);
  const [newName, setNewName] = useState('');

  const handleInsert = () => {
    if (newName.trim()) {
      onInsertPlaceholder(newName.trim());
      setNewName('');
      setShowInput(false);
    }
  };

  return (
    <div className="flex items-center gap-1 px-3 py-2 shrink-0" style={{ backgroundColor: '#141416', borderBottom: '1px solid #2A2A2E' }}>
      <button
        onClick={() => onFormat('bold')}
        className={btnBase}
        style={btnInactive}
        onMouseEnter={(e) => Object.assign(e.currentTarget.style, btnHover)}
        onMouseLeave={(e) => Object.assign(e.currentTarget.style, btnInactive)}
        title="粗体"
      >
        <Bold size={15} />
      </button>
      <button
        onClick={() => onFormat('h1')}
        className={btnBase}
        style={btnInactive}
        onMouseEnter={(e) => Object.assign(e.currentTarget.style, btnHover)}
        onMouseLeave={(e) => Object.assign(e.currentTarget.style, btnInactive)}
        title="标题1"
      >
        <Heading1 size={15} />
      </button>
      <button
        onClick={() => onFormat('h2')}
        className={btnBase}
        style={btnInactive}
        onMouseEnter={(e) => Object.assign(e.currentTarget.style, btnHover)}
        onMouseLeave={(e) => Object.assign(e.currentTarget.style, btnInactive)}
        title="标题2"
      >
        <Heading2 size={15} />
      </button>
      <button
        onClick={() => onFormat('list')}
        className={btnBase}
        style={btnInactive}
        onMouseEnter={(e) => Object.assign(e.currentTarget.style, btnHover)}
        onMouseLeave={(e) => Object.assign(e.currentTarget.style, btnInactive)}
        title="列表"
      >
        <List size={15} />
      </button>
      <div className="w-px h-5 mx-1" style={{ backgroundColor: '#2A2A2E' }} />

      {showInput ? (
        <div className="flex items-center gap-1">
          <input
            type="text"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleInsert()}
            placeholder="占位符名称"
            className={inputBase}
            style={{
              backgroundColor: '#0C0C0E',
              border: '1px solid #2A2A2E',
              color: '#E8E6E1',
              fontFamily: "'JetBrains Mono', monospace",
              width: '140px',
            }}
            autoFocus
          />
          <button
            onClick={handleInsert}
            className="px-2 py-1 text-xs transition-colors"
            style={{
              backgroundColor: '#D4A843',
              color: '#0C0C0E',
              fontFamily: "'JetBrains Mono', monospace",
              fontWeight: 500,
            }}
            onMouseEnter={(e) => e.currentTarget.style.backgroundColor = '#E5B84A'}
            onMouseLeave={(e) => e.currentTarget.style.backgroundColor = '#D4A843'}
          >
            插入
          </button>
          <button
            onClick={() => { setShowInput(false); setNewName(''); }}
            className="px-2 py-1 text-xs transition-colors"
            style={{
              backgroundColor: '#1A1A1D',
              color: '#6B6B70',
              border: '1px solid #2A2A2E',
              fontFamily: "'JetBrains Mono', monospace",
            }}
            onMouseEnter={(e) => e.currentTarget.style.color = '#E8E6E1'}
            onMouseLeave={(e) => e.currentTarget.style.color = '#6B6B70'}
          >
            取消
          </button>
        </div>
      ) : (
        <button
          onClick={() => setShowInput(true)}
          className="flex items-center gap-1 px-2 py-1 text-xs transition-colors"
          style={{
            backgroundColor: '#1A1A1D',
            color: '#D4A843',
            border: '1px solid #2A2A2E',
            fontFamily: "'JetBrains Mono', monospace",
            fontWeight: 500,
          }}
          onMouseEnter={(e) => { e.currentTarget.style.borderColor = '#D4A843'; }}
          onMouseLeave={(e) => { e.currentTarget.style.borderColor = '#2A2A2E'; }}
        >
          <Plus size={12} />
          占位符
        </button>
      )}
    </div>
  );
}

export default Toolbar;
