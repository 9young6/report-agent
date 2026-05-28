import { Component } from 'react';
import { AlertTriangle, RotateCcw } from 'lucide-react';

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('Workbench error:', error, errorInfo);
  }

  handleReload = () => {
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      return (
        <div
          className="flex h-screen flex-col items-center justify-center gap-4 px-6"
          style={{ backgroundColor: '#F7F5F2', color: '#1C1917' }}
        >
          <AlertTriangle size={40} style={{ color: '#DC2626' }} />
          <div
            className="text-lg font-semibold"
            style={{ fontFamily: "'Playfair Display', 'Noto Serif SC', Georgia, serif" }}
          >
            出错了
          </div>
          <div
            className="max-w-md text-center text-sm"
            style={{ color: '#78716C', fontFamily: "'JetBrains Mono', monospace" }}
          >
            {this.state.error?.message || '工作台发生未知错误'}
          </div>
          <button
            type="button"
            onClick={this.handleReload}
            className="flex items-center gap-2 px-4 py-2 text-sm"
            style={{
              backgroundColor: '#B8860B',
              color: '#F7F5F2',
              fontFamily: "'JetBrains Mono', monospace",
            }}
          >
            <RotateCcw size={14} />
            重新加载工作台
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}
