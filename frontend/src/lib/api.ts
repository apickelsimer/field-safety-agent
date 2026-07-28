import { config } from "./config";
import { QueryObject, EmergencyCheckQuery } from "../types";

export interface WorkOrder {
  work_order_id: string;
  asset_id: string;
  description: string;
  location_name: string;
  owner_name: string;
  priority: number;
  safetycheckresponse?: string;
  safetyCheckPerformedAt?: string;
  scheduled_start_timestamp: string;
  scheduled_finish_timestamp: string;
  status: string;
  location_details: {
    location_name: string;
    address: string;
    description: string;
    latitude: number;
    longitude: number;
  };
}

export interface WebSocketMessage {
  type: 'chunk' | 'trace' | 'status' | 'final' | 'error';
  content?: string | any;
  message?: string | WebSocketMessage;
  status?: string;
  traceType?: string;
  requestId?: string;
  safetyCheckResponse?: string;
  safetyCheckPerformedAt?: string;
  agentFramework?: string;
}

export const MOCK_WORK_ORDERS: WorkOrder[] = [
  {
    work_order_id: "WO001",
    asset_id: "TR-8821",
    description: "Transformer Oil Leak Repair & Thermal Check",
    location_name: "Dandenong Substation",
    owner_name: "John Smith",
    priority: 1,
    scheduled_start_timestamp: "2026-07-23T08:00:00Z",
    scheduled_finish_timestamp: "2026-07-23T16:00:00Z",
    status: "SCHEDULED",
    location_details: {
      location_name: "Dandenong Substation",
      address: "124 Princes Hwy, Dandenong VIC 3175",
      description: "High-voltage distribution substation",
      latitude: -37.9810,
      longitude: 145.2150
    }
  },
  {
    work_order_id: "WO002",
    asset_id: "CB-402",
    description: "Circuit Breaker Contact Resistance Measurement",
    location_name: "Clayton Terminal Station",
    owner_name: "Sarah Jenkins",
    priority: 2,
    scheduled_start_timestamp: "2026-07-23T09:00:00Z",
    scheduled_finish_timestamp: "2026-07-23T12:00:00Z",
    status: "IN_PROGRESS",
    location_details: {
      location_name: "Clayton Terminal Station",
      address: "Wellington Rd, Clayton VIC 3168",
      description: "Main grid interconnect hub",
      latitude: -37.9150,
      longitude: 145.1300
    }
  },
  {
    work_order_id: "WO004",
    asset_id: "TX-109",
    description: "Emergency High Voltage Bushing Sparking Repair",
    location_name: "Noble Park Substation",
    owner_name: "Michael Chang",
    priority: 1,
    scheduled_start_timestamp: "2026-07-23T06:00:00Z",
    scheduled_finish_timestamp: "2026-07-23T18:00:00Z",
    status: "URGENT",
    location_details: {
      location_name: "Noble Park Substation",
      address: "Corrigan Rd, Noble Park VIC 3174",
      description: "High-risk zone substation",
      latitude: -37.9650,
      longitude: 145.1750
    }
  }
];

export async function postWorkOrderQuery(): Promise<WorkOrder[]> {
  try {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 4000);
    const endpoint = config.WORKORDER_API_ENDPOINT || "http://localhost:8080/api/workorders";
    const res = await fetch(endpoint, {
      method: 'GET',
      headers: { 'Content-Type': 'application/json' },
      signal: controller.signal
    });
    clearTimeout(timeoutId);
    if (!res.ok) {
      throw new Error(`Failed to fetch work orders: ${res.statusText}`);
    }
    const data = await res.json();
    return (data && data.length > 0) ? data : MOCK_WORK_ORDERS;
  } catch (e: unknown) {
    console.warn("postWorkOrderQuery network request failed or timed out, using default mock work orders: ", e);
    return MOCK_WORK_ORDERS;
  }
}

export async function postSafetyCheckRequest(queryObject: QueryObject) {
  try {
    const endpoint = `${config.API_ENDPOINT || 'http://localhost:8080/api'}/safetycheck`;
    const res = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(queryObject)
    });
    return await res.json();
  } catch (e: unknown) {
    console.error("POST safetycheck failed: ", e);
  }
}

export async function postEmergencyCheckRequest(queryObject: EmergencyCheckQuery) {
  try {
    const endpoint = `${config.API_ENDPOINT || 'http://localhost:8080/api'}/emergencycheck`;
    const res = await fetch(endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(queryObject)
    });
    return await res.json();
  } catch (e: unknown) {
    console.error("POST emergencycheck failed: ", e);
  }
}

class SafetyCheckWebSocket {
  private socket: WebSocket | null = null;
  private messageHandlers: ((message: WebSocketMessage) => void)[] = [];
  private isConnected = false;

  public async connect(): Promise<void> {
    return new Promise((resolve, reject) => {
      if (this.socket && this.isConnected) {
        resolve();
        return;
      }
      try {
        const wsEndpoint = config.WEBSOCKET_API_ENDPOINT || "ws://localhost:8080/ws/safetycheck";
        this.socket = new WebSocket(wsEndpoint);

        this.socket.onopen = () => {
          console.log('GCP WebSocket connected to:', wsEndpoint);
          this.isConnected = true;
          resolve();
        };

        this.socket.onmessage = (event) => {
          try {
            const raw = JSON.parse(event.data);
            const msg: WebSocketMessage = raw.message ? raw.message : raw;
            this.messageHandlers.forEach(handler => handler(msg));
          } catch (error) {
            console.error('Error parsing WebSocket message:', error);
          }
        };

        this.socket.onclose = () => {
          console.log('WebSocket disconnected');
          this.isConnected = false;
        };

        this.socket.onerror = (error) => {
          console.error('WebSocket error:', error);
          if (!this.isConnected) {
            reject(error);
          }
        };
      } catch (error) {
        reject(error);
      }
    });
  }

  public disconnect(): void {
    if (this.socket) {
      this.socket.close();
      this.socket = null;
      this.isConnected = false;
    }
  }

  public async sendMessage(action: string, data: any): Promise<void> {
    if (!this.socket || !this.isConnected) {
      await this.connect();
    }
    const message = { action, ...data };
    this.socket?.send(JSON.stringify(message));
  }

  public async performSafetyCheck(queryObject: any): Promise<void> {
    await this.sendMessage('safetyCheck', queryObject);
  }

  public addMessageHandler(handler: (message: WebSocketMessage) => void): void {
    this.messageHandlers.push(handler);
  }

  public removeMessageHandler(handler: (message: WebSocketMessage) => void): void {
    this.messageHandlers = this.messageHandlers.filter(h => h !== handler);
  }

  public isSocketConnected(): boolean {
    return this.isConnected;
  }
}

export const safetyCheckWebSocket = new SafetyCheckWebSocket();
