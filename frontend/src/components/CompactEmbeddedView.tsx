import React, { useState, useEffect } from 'react';
import { WorkOrder, postWorkOrderQuery } from '../lib/api';
import A2UIRenderer, { A2UIMessage } from './A2UIRenderer';

export const CompactEmbeddedView: React.FC = () => {
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([]);
  const [selectedWoId, setSelectedWoId] = useState<string>('WO001');
  const [loading, setLoading] = useState<boolean>(true);
  const [analyzing, setAnalyzing] = useState<boolean>(false);
  const [traces, setTraces] = useState<string[]>([]);
  const [reportHtml, setReportHtml] = useState<string | null>(null);
  const [a2uiMessages, setA2uiMessages] = useState<A2UIMessage[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadWorkOrders = async () => {
      try {
        setLoading(true);
        const data = await postWorkOrderQuery();
        setWorkOrders(data);
        if (data.length > 0) {
          setSelectedWoId(data[0].work_order_id);
        }
      } catch (err) {
        console.error('Failed to load work orders:', err);
        setError('Unable to fetch work orders. Ensure backend on port 8080 is running.');
      } finally {
        setLoading(false);
      }
    };
    loadWorkOrders();
  }, []);

  const selectedWo = workOrders.find((w) => w.work_order_id === selectedWoId);

  const runSafetyCheck = () => {
    if (!selectedWo) return;
    setAnalyzing(true);
    setTraces([]);
    setReportHtml(null);
    setA2uiMessages([]);

    // Initialize mock sample A2UI dynamic surface payload based on codelab
    const initialA2UIPayload: A2UIMessage[] = [
      {
        createSurface: {
          surfaceId: 'field_safety_surface',
          catalogId: 'basic_catalog',
          rootComponentId: 'card_root'
        }
      },
      {
        updateComponents: {
          surfaceId: 'field_safety_surface',
          components: [
            {
              id: 'card_root',
              component: {
                Card: { child: 'column_main' }
              }
            },
            {
              id: 'column_main',
              component: {
                Column: {
                  children: {
                    explicitList: ['title_text', 'subtitle_text', 'divider_1', 'status_row', 'action_btn']
                  }
                }
              }
            },
            {
              id: 'title_text',
              component: {
                Text: { text: { path: 'title' }, usageHint: 'h1' }
              }
            },
            {
              id: 'subtitle_text',
              component: {
                Text: { text: { path: 'subtitle' }, usageHint: 'h2' }
              }
            },
            {
              id: 'divider_1',
              component: { Divider: {} }
            },
            {
              id: 'status_row',
              component: {
                Row: {
                  children: { explicitList: ['status_label', 'status_val'] }
                }
              }
            },
            {
              id: 'status_label',
              component: {
                Text: { text: { literalString: 'Safety Status:' }, usageHint: 'body' }
              }
            },
            {
              id: 'status_val',
              component: {
                Text: { text: { path: 'status' }, usageHint: 'body' }
              }
            },
            {
              id: 'action_btn',
              component: {
                Button: {
                  label: { literalString: 'Acknowledge Safety Briefing' },
                  action: {
                    name: 'acknowledge_briefing',
                    context: [{ key: 'wo_id', value: selectedWo.work_order_id }]
                  }
                }
              }
            }
          ]
        }
      },
      {
        dataModelUpdate: {
          surfaceId: 'field_safety_surface',
          items: [
            { key: 'title', valueString: `Work Order ${selectedWo.work_order_id} - Safety Inspection` },
            { key: 'subtitle', valueString: `Location: ${selectedWo.location_name} | Asset: ${selectedWo.asset_id}` },
            { key: 'status', valueString: 'COMPLIANT & READY' }
          ]
        }
      }
    ];

    setA2uiMessages(initialA2UIPayload);

    // Emit A2UI action to parent Gemini Enterprise window via postMessage
    try {
      if (window.parent && window.parent !== window) {
        window.parent.postMessage({
          type: 'a2ui_action',
          action: 'safetyCheckTriggered',
          data: {
            workOrderId: selectedWo.work_order_id,
            site: (selectedWo as any).site_location || selectedWo.location_name
          }
        }, '*');
      }
    } catch (e) {
      console.warn('postMessage to parent window skipped:', e);
    }

    const wsUrl = (window.APP_CONFIG as any)?.WEBSOCKET_URL || (window.APP_CONFIG as any)?.VITE_WEBSOCKET_API_ENDPOINT || `ws://${window.location.hostname}:8080/ws/safetycheck`;
    const socket = new WebSocket(wsUrl);

    socket.onopen = () => {
      socket.send(JSON.stringify({ workOrderDetails: selectedWo }));
    };

    socket.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        if (message.type === 'trace') {
          const content = message.content?.trace?.orchestrationTrace?.invocationInput?.text || 'Executing step...';
          setTraces((prev) => [...prev, content]);
        } else if (message.type === 'final') {
          setReportHtml(message.safetyCheckResponse || '<p>Safety check complete.</p>');
          setAnalyzing(false);
          socket.close();
        }
      } catch (e) {
        console.error('Failed to parse WebSocket message:', e);
      }
    };

    socket.onerror = (err) => {
      console.error('WebSocket error:', err);
      setError('Connection error. Falling back to REST API...');
      fallbackRest(selectedWo);
    };

    socket.onclose = () => {
      setAnalyzing(false);
    };
  };

  const fallbackRest = async (wo: WorkOrder) => {
    try {
      const apiBase = (window.APP_CONFIG as any)?.API_BASE_URL || (window.APP_CONFIG as any)?.VITE_API_ENDPOINT || `http://${window.location.hostname}:8080`;
      const res = await fetch(`${apiBase}/api/safetycheck`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ workOrderDetails: wo }),
      });
      const data = await res.json();
      setReportHtml(data.safetyCheckResponse || '<p>Safety check complete.</p>');
    } catch (e) {
      setError('REST API execution failed.');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleA2UIAction = (actionName: string, contextData: Record<string, string>) => {
    alert(`A2UI Interactive Action Triggered: ${actionName}\nContext: ${JSON.stringify(contextData)}`);
  };

  if (loading) {
    return (
      <div style={{ padding: '20px', fontFamily: 'system-ui, sans-serif', textAlign: 'center' }}>
        <p>Loading Gemini Field Safety Assistant...</p>
      </div>
    );
  }

  return (
    <div style={{
      fontFamily: 'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
      padding: '16px',
      backgroundColor: '#f8fafc',
      minHeight: '100vh',
      boxSizing: 'border-box'
    }}>
      {/* Header Banner */}
      <div style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '12px 16px',
        backgroundColor: '#1e293b',
        color: '#ffffff',
        borderRadius: '8px',
        marginBottom: '16px'
      }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <div>
            <h2 style={{ margin: 0, fontSize: '16px', fontWeight: 600 }}>Field Safety AI Assistant</h2>
            <p style={{ margin: 0, fontSize: '11px', color: '#94a3b8' }}>Gemini Enterprise & ADK A2UI Interface</p>
          </div>
        </div>
        <span style={{
          fontSize: '11px',
          backgroundColor: '#0284c7',
          padding: '4px 8px',
          borderRadius: '12px',
          fontWeight: 600
        }}>
          A2UI React Renderer
        </span>
      </div>

      {error && (
        <div style={{
          padding: '10px 14px',
          backgroundColor: '#fef2f2',
          border: '1px solid #fecaca',
          color: '#dc2626',
          borderRadius: '6px',
          fontSize: '13px',
          marginBottom: '12px'
        }}>
          Error: {error}
        </div>
      )}

      {/* Select Work Order & Trigger Section */}
      <div style={{
        backgroundColor: '#ffffff',
        padding: '14px',
        borderRadius: '8px',
        border: '1px solid #e2e8f0',
        marginBottom: '16px',
        boxShadow: '0 1px 3px rgba(0,0,0,0.05)'
      }}>
        <label style={{ display: 'block', fontSize: '12px', fontWeight: 600, color: '#475569', marginBottom: '6px' }}>
          SELECT WORK ORDER:
        </label>
        <select
          value={selectedWoId}
          onChange={(e) => setSelectedWoId(e.target.value)}
          disabled={analyzing}
          style={{
            width: '100%',
            padding: '10px',
            borderRadius: '6px',
            border: '1px solid #cbd5e1',
            fontSize: '14px',
            backgroundColor: '#ffffff',
            marginBottom: '12px'
          }}
        >
          {workOrders.map((wo) => (
            <option key={wo.work_order_id} value={wo.work_order_id}>
              {wo.work_order_id} — {wo.description} ({wo.location_name})
            </option>
          ))}
        </select>

        {selectedWo && (
          <div style={{ fontSize: '12px', color: '#64748b', marginBottom: '14px', lineHeight: 1.4 }}>
            <strong>Location:</strong> {selectedWo.location_name} | <strong>Asset:</strong> {selectedWo.asset_id}
          </div>
        )}

        <button
          onClick={runSafetyCheck}
          disabled={analyzing}
          style={{
            width: '100%',
            padding: '12px',
            backgroundColor: analyzing ? '#94a3b8' : '#2563eb',
            color: '#ffffff',
            border: 'none',
            borderRadius: '6px',
            fontSize: '14px',
            fontWeight: 600,
            cursor: analyzing ? 'not-allowed' : 'pointer',
            transition: 'background-color 0.2s'
          }}
        >
          {analyzing ? 'Performing AI Safety Check...' : 'Run AI Safety Check'}
        </button>
      </div>

      {/* Native A2UI Surface Rendering Section */}
      {a2uiMessages.length > 0 && (
        <div style={{
          backgroundColor: '#ffffff',
          padding: '16px',
          borderRadius: '8px',
          border: '1px solid #3b82f6',
          marginBottom: '16px',
          boxShadow: '0 2px 6px rgba(59, 130, 246, 0.1)'
        }}>
          <div style={{ fontSize: '13px', fontWeight: 600, color: '#1d4ed8', marginBottom: '12px' }}>
            Native A2UI Interactive Surface Component:
          </div>
          <A2UIRenderer messages={a2uiMessages} onAction={handleA2UIAction} />
        </div>
      )}

      {/* Real-time Traces */}
      {traces.length > 0 && (
        <div style={{
          backgroundColor: '#1e293b',
          color: '#38bdf8',
          padding: '12px',
          borderRadius: '8px',
          fontSize: '12px',
          marginBottom: '16px',
          fontFamily: 'monospace'
        }}>
          <div style={{ fontWeight: 'bold', color: '#e2e8f0', marginBottom: '6px' }}>ADK Multi-Agent Live Traces:</div>
          {traces.map((t, idx) => (
            <div key={idx} style={{ marginBottom: '4px' }}>▸ {t}</div>
          ))}
        </div>
      )}

      {/* Safety Report Result */}
      {reportHtml && (
        <div style={{
          backgroundColor: '#ffffff',
          padding: '16px',
          borderRadius: '8px',
          border: '1px solid #cbd5e1',
          boxShadow: '0 2px 8px rgba(0,0,0,0.06)'
        }}>
          <div style={{
            fontSize: '14px',
            fontWeight: 'bold',
            color: '#166534',
            marginBottom: '10px',
            paddingBottom: '6px',
            borderBottom: '2px solid #bbf7d0'
          }}>
            ✅ Verified Safety Briefing
          </div>
          <div
            dangerouslySetInnerHTML={{ __html: reportHtml }}
            style={{ fontSize: '13px', lineHeight: '1.5', color: '#1e293b' }}
          />
        </div>
      )}
    </div>
  );
};

export default CompactEmbeddedView;

