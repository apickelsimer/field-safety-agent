import { useNavigate, useOutletContext } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { WorkOrder, postWorkOrderQuery } from './lib/api';
const StatusBadge = ({ status }: { status: string }) => {
  const isApproved = status === "Approved" || status === "Completed";
  const isInProgress = status === "In Progress" || status === "Active";
  const isPending = status === "Pending" || status === "Scheduled";

  const dotColor = isApproved
    ? "bg-emerald-500"
    : isInProgress
    ? "bg-[#4285f4]"
    : isPending
    ? "bg-amber-500"
    : "bg-red-500";

  return (
    <div className="flex items-center gap-1.5 text-[11px] font-semibold text-[var(--m3-text-muted)] tracking-tight">
      <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${dotColor}`}></span>
      <span className="truncate">{status}</span>
    </div>
  );
};

const WorkOrderList = () => {
  const navigate = useNavigate();
  const outletCtx = useOutletContext<{ setGeminiPrompt?: (prompt: string) => void }>() || {};
  const setGeminiPrompt = outletCtx.setGeminiPrompt;
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchWorkOrders = async () => {
      try {
        setLoading(true);
        const data = await postWorkOrderQuery();
        setWorkOrders(data);
        setError(null);
      } catch (err) {
        console.error("Failed to fetch work orders:", err);
        setError("Failed to load work orders. Please ensure GCP backend server is running.");
      } finally {
        setLoading(false);
      }
    };
    fetchWorkOrders();
  }, []);

  if (loading) {
    return <div className="p-8 text-center text-slate-600 dark:text-slate-400 font-medium animate-pulse">Loading Field Safety Work Orders...</div>;
  }
  if (error) {
    return <div className="p-6 text-center text-red-600 bg-red-50 dark:bg-red-950/40 rounded-xl border border-red-200 dark:border-red-800 m-4">{error}</div>;
  }

  return (
    <div className="p-2 space-y-6">
      <div className="flex items-center gap-2 pb-1">
        <h1 className="text-2xl font-bold text-[var(--m3-text)] tracking-tight">Work Orders</h1>
        <div className="relative group cursor-pointer flex items-center">
          <div className="w-5 h-5 rounded-full border border-[var(--m3-text-muted)] text-[var(--m3-text-muted)] flex items-center justify-center text-xs font-mono font-bold hover:border-[var(--m3-primary)] hover:text-[var(--m3-primary)] transition-colors">
            i
          </div>
          <div className="absolute left-0 top-full mt-2 hidden group-hover:block z-50 w-72 p-3 bg-[var(--m3-surface)] border border-[var(--m3-border)] shadow-md rounded-none text-xs text-[var(--m3-text-muted)] leading-relaxed">
            Select an active work order below to run real-time AI safety briefings, inspect VicEmergency hazard feeds, or review asset specifications.
          </div>
        </div>
      </div>

      <div className="flex flex-col gap-3">
        {workOrders.map((wo) => (
          <div
            key={wo.work_order_id}
            onClick={() => navigate(`/workorder/${wo.work_order_id}`, { state: { workOrder: wo } })}
            className="bg-[var(--m3-surface)] border border-[var(--m3-border)] rounded-none p-4 cursor-pointer flex flex-col md:flex-row md:items-center justify-between gap-4 group hover:border-[var(--m3-primary)] hover:bg-[var(--m3-surface-variant)]/40 transition-all duration-200"
          >
            {/* Left Column (Fixed Width 96px for identical vertical alignment across all cards) */}
            <div className="w-24 flex-shrink-0 flex flex-col items-start gap-1.5">
              <span className="font-bold text-xs text-[var(--m3-primary)] bg-[var(--m3-primary-light)] px-2 py-0.5 rounded-none border border-[var(--m3-border)] tracking-wide">
                {wo.work_order_id}
              </span>
              <StatusBadge status={wo.status} />
            </div>

            {/* Middle Column (Flexible expanding width with zero title truncation) */}
            <div className="min-w-0 flex-1 flex flex-col justify-center">
              <div className="flex flex-wrap items-baseline gap-2">
                <h3 className="font-bold text-sm text-[var(--m3-text)] group-hover:text-[var(--m3-primary)] transition-colors">
                  {wo.location_name}
                </h3>
                <span className="text-[11px] font-mono text-[var(--m3-text-muted)]">
                  | {wo.asset_id}
                </span>
              </div>
              
              <p className="text-xs text-[var(--m3-text-muted)] mt-1 line-clamp-1 leading-normal">
                {wo.description}
              </p>
            </div>

            {/* Right Column (Fixed Action Buttons with identical height, padding, and typography) */}
            <div className="flex items-center gap-2 flex-shrink-0 pt-2 md:pt-0 border-t md:border-t-0 border-[var(--m3-border)]">
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  navigate(`/workorder/${wo.work_order_id}`, { state: { workOrder: wo } });
                }}
                className="px-3 py-1.5 rounded-none bg-[var(--m3-surface-variant)] hover:bg-[var(--m3-border)] text-[var(--m3-text)] font-semibold text-xs transition-colors border border-[var(--m3-border)]"
              >
                <span>View Details</span>
              </button>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  if (setGeminiPrompt) {
                    setGeminiPrompt(`Generate field safety briefing for ${wo.work_order_id} at ${wo.location_name}`);
                  }
                }}
                className="px-3 py-1.5 rounded-none bg-gradient-to-r from-[#4285f4] to-[#a142f4] hover:opacity-90 text-white font-semibold text-xs transition-all shadow-xs"
              >
                <span>AI Briefing</span>
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

function App() {
  return <WorkOrderList />;
}

export default App;
