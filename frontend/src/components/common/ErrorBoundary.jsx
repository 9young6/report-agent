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
          <div className="text-lg font-semibold">页面发生错误</div>
          <div className="max-w-md text-center text-sm" style={{ color: '#78716C' }}>
            {this.state.error?.message || '工作台渲染失败。'}
          </div>
          <button
            type="button"
            onClick={this.handleReload}
            className="flex items-center gap-2 px-4 py-2 text-sm rounded-md"
            style={{ backgroundColor: '#B8860B', color: '#F7F5F2' }}
          >
            <RotateCcw size={14} />
            重新加载
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}
