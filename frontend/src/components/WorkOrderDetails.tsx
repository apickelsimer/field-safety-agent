import { useLocation, useNavigate, useOutletContext } from 'react-router-dom';
import { useState } from 'react';
import '@components/WorkOrderDetails.css';
import 'leaflet/dist/leaflet.css';
import { postEmergencyCheckRequest } from '@lib/api';
import UnifiedMap from '@components/UnifiedMap';
import { Emergency } from '@/types/emergency';

interface LocationDetails {
  latitude: number;
  longitude: number;
}

interface WorkOrder {
  work_order_id: string;
  description: string;
  asset_id: string;
  scheduled_start_timestamp: string;
  scheduled_finish_timestamp: string;
  owner_name: string;
  status: string;
  priority: string;
  location_name: string;
  location_details?: LocationDetails;
  safetyCheckResponse?: string;
  safetyCheckPerformedAt?: string;
}

const WorkOrderDetails = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const outletCtx = useOutletContext<{ setGeminiPrompt?: (prompt: string) => void }>() || {};
  const setGeminiPrompt = outletCtx.setGeminiPrompt;
  const workOrder = location.state?.workOrder as WorkOrder;
  const [loadingEmergencies, setLoadingEmergencies] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [emergencies, setEmergencies] = useState<Emergency[]>([]);
  
  if (!workOrder) {
    return (
      <div className="p-8 text-center bg-[var(--m3-surface)] rounded-2xl border border-[var(--m3-border)] m-6">
        <p className="text-[var(--m3-text-muted)] font-medium mb-4">No details found for this Work Order.</p>
        <button onClick={() => navigate("/")} className="px-4 py-2 rounded-xl bg-[var(--m3-primary)] text-white font-medium text-sm">
          Return to Work Order Queue
        </button>
      </div>
    );
  }

  const performEmergencyCheck = async (sendToChat: boolean = true) => {
    try {
      setLoadingEmergencies(true);
      const latitude = workOrder.location_details?.latitude;
      const longitude = workOrder.location_details?.longitude;
      if (latitude === undefined || longitude === undefined) {
        throw new Error('Work order location details are incomplete.');
      }
      const response = await postEmergencyCheckRequest({ latitude, longitude });
      setEmergencies(response as Emergency[]);
      setError(null);

      if (sendToChat && setGeminiPrompt) {
        setGeminiPrompt(`Check active VicEmergency hazard feeds and location alerts within 20km of ${workOrder.location_name} (Lat: ${latitude}, Lng: ${longitude}).`);
      }
    } catch (err) {
      setError('Failed to initiate emergency check');
    } finally {
      setLoadingEmergencies(false);
    }
  };

  const sendPromptToChat = (promptText: string) => {
    if (setGeminiPrompt) {
      setGeminiPrompt(promptText);
    }
  };

  return (
    <div className="space-y-6 pb-8">
      {/* Elevated Persistent Top Header Action Bar */}
      <div className="m3-card p-4 bg-[var(--m3-surface)]/95 sticky top-0 z-30 backdrop-blur-md border-b border-[var(--m3-border)] shadow-md flex flex-col md:flex-row md:items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            onClick={() => navigate("/")}
            className="px-3.5 py-2 rounded-xl bg-[var(--m3-surface-variant)] hover:bg-[var(--m3-border)] text-[var(--m3-text)] font-semibold text-xs transition-colors flex items-center gap-1.5 border border-[var(--m3-border)]"
          >
            <span>Back to Queue</span>
          </button>
          <div className="h-6 w-[1px] bg-[var(--m3-border)] hidden md:block"></div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-mono font-bold text-base text-[var(--m3-primary)] bg-[var(--m3-primary-light)] px-2 py-0.5 rounded border border-[var(--m3-border)]">
                {workOrder.work_order_id}
              </span>
              <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${
                workOrder.status === 'Approved' ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300' :
                workOrder.status === 'In Progress' ? 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300' : 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
              }`}>
                {workOrder.status}
              </span>
            </div>
            <h1 className="font-bold text-xl text-[var(--m3-text)] mt-1">{workOrder.location_name}</h1>
          </div>
        </div>

        <div className="flex items-center gap-2.5 flex-wrap">
          <button
            onClick={() => sendPromptToChat(`Generate a comprehensive field safety briefing and hazard assessment for work order ${workOrder.work_order_id} at ${workOrder.location_name} (${workOrder.description}).`)}
            className="px-4 py-2 rounded-xl bg-gradient-to-r from-[#4285f4] to-[#a142f4] hover:opacity-90 text-white font-semibold text-xs transition-all shadow-md flex items-center gap-1.5"
          >
            <span>Run AI Safety Briefing</span>
          </button>
        </div>
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Metadata & Dedicated AI Action Center (1 col on large screen) */}
        <div className="lg:col-span-1 space-y-6">
          <div className="m3-card p-5 space-y-4">
            <h3 className="font-bold text-base text-[var(--m3-text)] pb-3 border-b border-[var(--m3-border)] flex items-center gap-2">
              <span>Work Order Specifications</span>
            </h3>
            
            <div className="space-y-3 text-sm">
              <div>
                <span className="text-xs font-semibold text-[var(--m3-text-muted)] uppercase tracking-wider block">Description</span>
                <p className="text-[var(--m3-text)] mt-0.5 leading-relaxed font-medium">{workOrder.description}</p>
              </div>

              <div className="grid grid-cols-2 gap-3 pt-2">
                <div className="bg-[var(--m3-surface-variant)] p-3 rounded-xl border border-[var(--m3-border)]">
                  <span className="text-[10px] font-bold text-[var(--m3-text-muted)] uppercase block">Asset Identifier</span>
                  <span className="font-mono font-bold text-[var(--m3-text)] text-sm mt-0.5 block">{workOrder.asset_id}</span>
                </div>
                <div className="bg-[var(--m3-surface-variant)] p-3 rounded-xl border border-[var(--m3-border)]">
                  <span className="text-[10px] font-bold text-[var(--m3-text-muted)] uppercase block">Priority Level</span>
                  <span className="font-bold text-red-600 dark:text-red-400 text-sm mt-0.5 block">{workOrder.priority}</span>
                </div>
              </div>

              <div className="pt-2 space-y-2 text-xs text-[var(--m3-text)]">
                <div className="flex justify-between py-1.5 border-b border-[var(--m3-border)]">
                  <span className="text-[var(--m3-text-muted)]">Scheduled Start</span>
                  <span className="font-medium">{new Date(workOrder.scheduled_start_timestamp).toLocaleString()}</span>
                </div>
                <div className="flex justify-between py-1.5 border-b border-[var(--m3-border)]">
                  <span className="text-[var(--m3-text-muted)]">Scheduled Finish</span>
                  <span className="font-medium">{new Date(workOrder.scheduled_finish_timestamp).toLocaleString()}</span>
                </div>
                <div className="flex justify-between py-1.5">
                  <span className="text-[var(--m3-text-muted)]">Assigned Owner</span>
                  <span className="font-medium">{workOrder.owner_name || 'Unassigned Field Team'}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Dedicated Gemini AI Assistant Quick Actions Card (New Home for All Actions) */}
          <div className="m3-card p-5 space-y-4 border-2 border-[var(--m3-primary)]/40 bg-[var(--m3-surface)]">
            <div className="flex items-center justify-between pb-3 border-b border-[var(--m3-border)]">
              <h3 className="font-bold text-base text-[var(--m3-text)] flex items-center gap-2">
                <span>AI Assistant Actions</span>
              </h3>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-[var(--m3-primary-light)] text-[var(--m3-primary)] uppercase">
                A2A Connected
              </span>
            </div>
            
            <p className="text-xs text-[var(--m3-text-muted)] leading-relaxed">
              Click any quick action below to instantly launch an AI hazard briefing, verify environmental conditions, or inspect live VicEmergency feeds in the chat panel:
            </p>

            <div className="space-y-2.5 pt-1">
              <button
                onClick={() => sendPromptToChat(`Generate a comprehensive field safety briefing and hazard assessment for work order ${workOrder.work_order_id} at ${workOrder.location_name} (${workOrder.description}).`)}
                className="w-full text-left px-3.5 py-2.5 rounded-xl bg-[var(--m3-surface-variant)] hover:bg-[var(--m3-primary-light)] text-[var(--m3-text)] font-semibold text-xs transition-all border border-[var(--m3-border)] flex items-center justify-between group"
              >
                <span>Run Comprehensive Safety Briefing</span>
                <span className="text-[var(--m3-primary)] group-hover:translate-x-0.5 transition-transform font-bold">›</span>
              </button>

              <button
                onClick={() => performEmergencyCheck(true)}
                disabled={loadingEmergencies}
                className="w-full text-left px-3.5 py-2.5 rounded-xl bg-[var(--m3-surface-variant)] hover:bg-[var(--m3-primary-light)] text-[var(--m3-text)] font-semibold text-xs transition-all border border-[var(--m3-border)] flex items-center justify-between group disabled:opacity-50"
              >
                <span className="flex items-center gap-2">
                  <span>Check VicEmergency Warnings</span>
                  {loadingEmergencies && <span className="w-3 h-3 border-2 border-[var(--m3-primary)] border-t-transparent rounded-full animate-spin"></span>}
                </span>
                <span className="text-[var(--m3-primary)] group-hover:translate-x-0.5 transition-transform font-bold">›</span>
              </button>

              <button
                onClick={() => sendPromptToChat(`Fetch the 5-day weather forecast and environmental working conditions for ${workOrder.location_name}.`)}
                className="w-full text-left px-3.5 py-2.5 rounded-xl bg-[var(--m3-surface-variant)] hover:bg-[var(--m3-primary-light)] text-[var(--m3-text)] font-semibold text-xs transition-all border border-[var(--m3-border)] flex items-center justify-between group"
              >
                <span>Get Site Weather Forecast</span>
                <span className="text-[var(--m3-primary)] group-hover:translate-x-0.5 transition-transform font-bold">›</span>
              </button>

              <button
                onClick={() => sendPromptToChat(`What personal protective equipment (PPE) and safety precautions are required for asset ${workOrder.asset_id} during ${workOrder.description}?`)}
                className="w-full text-left px-3.5 py-2.5 rounded-xl bg-[var(--m3-surface-variant)] hover:bg-[var(--m3-primary-light)] text-[var(--m3-text)] font-semibold text-xs transition-all border border-[var(--m3-border)] flex items-center justify-between group"
              >
                <span>Verify PPE & Safety Equipment</span>
                <span className="text-[var(--m3-primary)] group-hover:translate-x-0.5 transition-transform font-bold">›</span>
              </button>
            </div>
          </div>
        </div>

        {/* Right Column: Intuitive Map Nesting & VicEmergency Feeds (2 cols on large screen) */}
        <div className="lg:col-span-2 space-y-6">
          {workOrder.location_details?.latitude && workOrder.location_details?.longitude ? (
            <UnifiedMap 
              centerPoint={[
                workOrder.location_details.longitude,
                workOrder.location_details.latitude,
              ]}
              description={workOrder.location_name} 
              emergencies={emergencies}
            />
          ) : (
            <div className="m3-card p-8 text-center text-[var(--m3-text-muted)]">
              No GPS coordinates available for this infrastructure asset.
            </div>
          )}

          {/* Safety Analysis Error Display */}
          {error && (
            <div className="m3-card p-5 bg-red-50 dark:bg-red-950/40 border-red-200 dark:border-red-800 text-red-700 dark:text-red-300">
              <h3 className="font-bold text-base mb-1">Emergency Alert Error</h3>
              <p className="text-xs">{error}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default WorkOrderDetails;