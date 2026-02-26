import { useCallback, useRef } from 'react';
import { useWorkflowStore } from './useWorkflow';
import type { WsMessage } from '../types/workflow';

export function useWebSocket() {
  const wsRef = useRef<WebSocket | null>(null);
  const store = useWorkflowStore();

  const execute = useCallback(
    (workflowId: string, input: Record<string, any>) => {
      const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
      const ws = new WebSocket(`${protocol}://${window.location.host}/ws/execute/${workflowId}`);
      wsRef.current = ws;

      store.resetExecutionState();
      store.setIsExecuting(true);

      ws.onopen = () => {
        ws.send(JSON.stringify({ type: 'execute', input }));
      };

      ws.onmessage = (event) => {
        const msg: WsMessage = JSON.parse(event.data);

        switch (msg.type) {
          case 'node_start':
            if (msg.node_id) store.setNodeExecutionStatus(msg.node_id, 'running');
            break;
          case 'node_complete':
            if (msg.node_id) store.setNodeExecutionStatus(msg.node_id, 'success', msg.output);
            break;
          case 'node_error':
            if (msg.node_id) store.setNodeExecutionStatus(msg.node_id, 'error');
            break;
          case 'execution_complete':
            store.setExecutionOutput(msg.output ?? null);
            store.setIsExecuting(false);
            ws.close();
            break;
          case 'execution_error':
          case 'error':
            store.setIsExecuting(false);
            store.setExecutionOutput({ error: msg.error });
            ws.close();
            break;
        }
      };

      ws.onerror = () => {
        store.setIsExecuting(false);
      };

      ws.onclose = () => {
        store.setIsExecuting(false);
      };
    },
    [store],
  );

  const cancel = useCallback(() => {
    wsRef.current?.close();
    store.setIsExecuting(false);
  }, [store]);

  return { execute, cancel };
}
