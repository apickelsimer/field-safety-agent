import React from 'react';
import { useState, useEffect } from 'react';

// Interfaces for A2UI Message protocol types
export interface A2UIValueBinding {
  literalString?: string;
  path?: string;
}

export interface A2UIActionContext {
  key: string;
  value: A2UIValueBinding | string;
}

export interface A2UIAction {
  name: string;
  context?: A2UIActionContext[];
}

export interface A2UIComponentProps {
  text?: A2UIValueBinding | string;
  label?: A2UIValueBinding | string;
  usageHint?: string;
  url?: A2UIValueBinding | string;
  src?: A2UIValueBinding | string;
  child?: string;
  children?: { explicitList?: string[] } | string[];
  options?: { explicitList?: Array<{ value?: string; id?: string; label?: A2UIValueBinding | string }> } | Array<{ value?: string; id?: string; label?: A2UIValueBinding | string }>;
  action?: A2UIAction;
  value?: A2UIValueBinding | string;
  placeholder?: string;
}

export interface A2UIComponent {
  [componentType: string]: A2UIComponentProps;
}

export interface A2UIComponentsMap {
  [id: string]: A2UIComponent;
}

export interface A2UIMessage {
  kind?: string;
  createSurface?: {
    surfaceId: string;
    catalogId?: string;
    rootComponentId: string;
  };
  updateComponents?: {
    surfaceId: string;
    components: Array<{ id: string; component: A2UIComponent }>;
  };
  dataModelUpdate?: {
    surfaceId: string;
    items: Array<{ key: string; valueString?: string; valueDouble?: number }>;
  };
  updateDataModel?: {
    surfaceId: string;
    data: Record<string, unknown>;
  };
}

interface A2UIRendererProps {
  messages: A2UIMessage[];
  onAction?: (actionName: string, contextData: Record<string, string>) => void;
}

export const A2UIRenderer: React.FC<A2UIRendererProps> = ({ messages, onAction }) => {
  const [rootId, setRootId] = useState<string | null>(null);
  const [componentsMap, setComponentsMap] = useState<A2UIComponentsMap>({});
  const [dataModel, setDataModel] = useState<Record<string, unknown>>({});

  useEffect(() => {
    let currentRoot = rootId;
    const newComponents = { ...componentsMap };
    const newDataModel = { ...dataModel };

    messages.forEach((msg) => {
      // 1. Create Surface
      if (msg.createSurface) {
        currentRoot = msg.createSurface.rootComponentId;
      }
      // 2. Update Components
      if (msg.updateComponents) {
        msg.updateComponents.components.forEach((c) => {
          newComponents[c.id] = c.component;
        });
      }
      // 3. Data Model Update (list of key-value string/double items)
      if (msg.dataModelUpdate) {
        msg.dataModelUpdate.items.forEach((item) => {
          const val = item.valueDouble !== undefined ? item.valueDouble : item.valueString;
          newDataModel[item.key] = val;
        });
      }
      // 4. Update Data Model (record object)
      if (msg.updateDataModel && msg.updateDataModel.data) {
        Object.assign(newDataModel, msg.updateDataModel.data);
      }
    });

    if (currentRoot !== rootId) setRootId(currentRoot);
    setComponentsMap(newComponents);
    setDataModel(newDataModel);
  }, [messages]);

  // Value resolution helper
  const resolveValue = (valObj: A2UIValueBinding | string | undefined): string => {
    if (valObj === undefined || valObj === null) return '';
    if (typeof valObj === 'string') return valObj;
    if (valObj.literalString !== undefined) return valObj.literalString;
    if (valObj.path !== undefined) {
      const val = dataModel[valObj.path];
      return val !== undefined ? String(val) : '';
    }
    return JSON.stringify(valObj);
  };

  const handleActionClick = (action?: A2UIAction) => {
    if (!action) return;
    const contextData: Record<string, string> = {};
    if (action.context) {
      action.context.forEach((ctx) => {
        contextData[ctx.key] = resolveValue(ctx.value as A2UIValueBinding | string);
      });
    }
    if (onAction) {
      onAction(action.name, contextData);
    }
  };

  const renderComponent = (id: string): React.ReactNode => {
    const compDesc = componentsMap[id];
    if (!compDesc) return null;

    const compType = Object.keys(compDesc)[0];
    const props = compDesc[compType];

    switch (compType) {
      case 'Column': {
        const children = (props.children as { explicitList?: string[] })?.explicitList ||
          (Array.isArray(props.children) ? props.children : []);
        return (
          <div key={id} className="a2ui-column" style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
            {children.map((childId) => renderComponent(childId))}
          </div>
        );
      }
      case 'Row': {
        const children = (props.children as { explicitList?: string[] })?.explicitList ||
          (Array.isArray(props.children) ? props.children : []);
        return (
          <div key={id} className="a2ui-row" style={{ display: 'flex', flexDirection: 'row', gap: '8px', alignItems: 'center' }}>
            {children.map((childId) => renderComponent(childId))}
          </div>
        );
      }
      case 'Card': {
        return (
          <div key={id} className="a2ui-card" style={{ border: '1px solid #e1e8ed', borderRadius: '8px', padding: '16px', backgroundColor: '#ffffff', boxShadow: '0 2px 4px rgba(0,0,0,0.05)', marginTop: '8px' }}>
            {props.child && renderComponent(props.child)}
          </div>
        );
      }
      case 'Text': {
        const textVal = resolveValue(props.text);
        const tag = props.usageHint === 'h1' ? 'h3' : props.usageHint === 'h2' ? 'h4' : 'p';
        return React.createElement(tag, { key: id, style: { margin: '0 0 6px 0', color: '#1a202c' } }, textVal);
      }
      case 'Image': {
        const srcVal = resolveValue(props.url) || resolveValue(props.src);
        return (
          <img key={id} src={srcVal} alt="A2UI visual" style={{ maxWidth: '100%', borderRadius: '6px', display: 'block', marginTop: '8px' }} />
        );
      }
      case 'WebFrameUrl':
      case 'WebFrame': {
        const urlVal = resolveValue(props.url) || resolveValue(props.src);
        return (
          <div key={id} style={{ width: '100%', marginTop: '8px', borderRadius: '8px', overflow: 'hidden', border: '1px solid #cbd5e1' }}>
            <iframe
              src={urlVal}
              title="Google Maps Location"
              style={{ width: '100%', height: '350px', border: 0 }}
              allowFullScreen
              loading="lazy"
              referrerPolicy="no-referrer-when-downgrade"
            />
          </div>
        );
      }
      case 'Divider': {
        return <hr key={id} style={{ border: '0', borderTop: '1px solid #e2e8f0', margin: '12px 0' }} />;
      }
      case 'Button': {
        let labelVal = props.label ? resolveValue(props.label) : '';
        if (!labelVal && props.child) {
          const childComp = componentsMap[props.child];
          if (childComp && childComp.Text) {
            labelVal = resolveValue(childComp.Text.text);
          }
        }
        return (
          <button
            key={id}
            className="a2ui-button"
            style={{
              padding: '8px 16px',
              borderRadius: '6px',
              backgroundColor: '#0284c7',
              color: '#ffffff',
              border: 'none',
              fontWeight: 600,
              cursor: 'pointer',
              marginTop: '4px'
            }}
            onClick={() => handleActionClick(props.action)}
          >
            {labelVal || 'Submit'}
          </button>
        );
      }
      case 'MultipleChoice': {
        const labelVal = resolveValue(props.label);
        const optionsList = (props.options as { explicitList?: Array<{ value?: string; id?: string; label?: A2UIValueBinding | string }> })?.explicitList ||
          (Array.isArray(props.options) ? props.options : []);

        return (
          <div key={id} className="a2ui-select-container" style={{ display: 'flex', flexDirection: 'column', gap: '4px', margin: '8px 0' }}>
            {labelVal && <label style={{ fontSize: '13px', fontWeight: 'bold' }}>{labelVal}</label>}
            <select style={{ padding: '8px', borderRadius: '4px', border: '1px solid #cbd5e1' }}>
              {optionsList.map((opt, i) => (
                <option key={i} value={opt.value || opt.id || ''}>
                  {resolveValue(opt.label)}
                </option>
              ))}
            </select>
          </div>
        );
      }
      default:
        return null;
    }
  };

  if (!rootId || !componentsMap[rootId]) {
    return null;
  }

  return (
    <div className="a2ui-surface-root" style={{ width: '100%' }}>
      {renderComponent(rootId)}
    </div>
  );
};

export default A2UIRenderer;
