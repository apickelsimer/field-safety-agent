import React, { useState, useEffect } from 'react';
import {
  Modal,
  Box,
  SpaceBetween,
  Header,
  FormField,
  RadioGroup,
  Button,
  Alert,
  Popover
} from "@cloudscape-design/components";

export let currentFramework: 'GCP_VertexAI_AgentPlatform' | 'Gemini2_0_Flash' = 'GCP_VertexAI_AgentPlatform';

const savedFramework = localStorage.getItem('preferredAgentFramework');
if (savedFramework === 'GCP_VertexAI_AgentPlatform' || savedFramework === 'Gemini2_0_Flash') {
  currentFramework = savedFramework;
}

interface UserProfileProps {
  visible: boolean;
  onDismiss: () => void;
  onFrameworkChange?: (framework: string) => void;
}

type AgentFramework = 'GCP_VertexAI_AgentPlatform' | 'Gemini2_0_Flash';

interface FrameworkOption {
  value: AgentFramework;
  label: string;
  description: string;
  features: string[];
}

const frameworkOptions: FrameworkOption[] = [
  {
    value: 'GCP_VertexAI_AgentPlatform',
    label: 'Google Cloud Vertex AI Agent Platform',
    description: 'Multi-agent orchestration powered by Gemini 2.0/1.5 & Vertex AI Agent Builder',
    features: [
      'Multi-agent collaboration (Supervisor, Weather, Location Hazards, Emergency)',
      'Real-time streaming reasoning traces & tool execution status over WebSockets',
      'Firestore NoSQL integration & VicEmergency / Open-Meteo REST tool integration'
    ],
  },
  {
    value: 'Gemini2_0_Flash',
    label: 'Gemini 2.0 Flash Enterprise Agent',
    description: 'High-speed low-latency multi-agent reasoning engine on GCP',
    features: [
      'Ultra-fast briefing synthesis',
      'Native function calling & structured output verification',
      'Cloud Run serverless scaling'
    ],
  }
];

const UserProfile: React.FC<UserProfileProps> = ({
  visible,
  onDismiss,
  onFrameworkChange
}) => {
  const [selectedFramework, setSelectedFramework] = useState<AgentFramework>(() => currentFramework);
  const [loading, setLoading] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem('preferredAgentFramework');
    if (saved === 'GCP_VertexAI_AgentPlatform' || saved === 'Gemini2_0_Flash') {
      setSelectedFramework(saved);
      currentFramework = saved;
    }
  }, [visible]);

  const handleSave = async () => {
    setLoading(true);
    try {
      if (onFrameworkChange) {
        onFrameworkChange(selectedFramework);
      }
      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (error) {
      console.error('Error saving preferences:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      onDismiss={onDismiss}
      visible={visible}
      header="GCP User Profile & Agent Platform Settings"
      footer={
        <Box float="right">
          <SpaceBetween direction="horizontal" size="xs">
            <Button variant="link" onClick={onDismiss}>
              Close
            </Button>
            <Button 
              variant="primary" 
              onClick={handleSave}
              loading={loading}
            >
              Save Preferences
            </Button>
          </SpaceBetween>
        </Box>
      }
      size="medium"
    >
      <SpaceBetween direction="vertical" size="l">
        <Box>
          <Header variant="h3">Account & GCP Project Information</Header>
          <SpaceBetween direction="vertical" size="s">
            <Box>
              <strong>User Role:</strong> Field Safety Officer / Field Technician
            </Box>
            <Box>
              <strong>GCP Deployment Target:</strong> Vertex AI Agent Platform / Cloud Run / Firestore
            </Box>
          </SpaceBetween>
        </Box>

        {saveSuccess && (
          <Alert type="success" dismissible onDismiss={() => setSaveSuccess(false)}>
            Preferences saved successfully!
          </Alert>
        )}

        <Box>
          <Header 
            variant="h3"
            description="Configure AI model & agent framework settings for safety analysis"
          >
            Agent Engine Settings
          </Header>
          
          <SpaceBetween direction="vertical" size="m">
            <FormField
              label={
                <SpaceBetween direction="horizontal" size="xs">
                  <span>GCP Agent Platform Selection</span>
                  <Popover
                    dismissButton={false}
                    position="top"
                    size="medium"
                    triggerType="custom"
                    content={
                      <Box>
                        <Header variant="h3">Field Safety Platform Features</Header>
                        <SpaceBetween direction="vertical" size="s">
                          <Box>
                            <strong>Vertex AI Agent Platform:</strong> Full multi-agent orchestration
                            with live trace events for Location, Weather, and Emergency checks.
                          </Box>
                        </SpaceBetween>
                      </Box>
                    }
                  >
                    <Button variant="icon" iconName="status-info" />
                  </Popover>
                </SpaceBetween>
              }
              description="Choose the agent framework engine for field safety analysis."
            >
              <RadioGroup
                onChange={({ detail }) => {
                  const newFramework = detail.value as AgentFramework;
                  setSelectedFramework(newFramework);
                  currentFramework = newFramework;
                  localStorage.setItem('preferredAgentFramework', newFramework);
                }}
                value={selectedFramework}
                items={frameworkOptions.map(option => ({
                  value: option.value,
                  label: (
                    <SpaceBetween direction="vertical" size="xs">
                      <SpaceBetween direction="horizontal" size="s">
                        <strong>{option.label}</strong>
                      </SpaceBetween>
                      <Box fontSize="body-s" color="text-body-secondary">
                        {option.description}
                      </Box>
                      <Box fontSize="body-s">
                        <strong>Key Features:</strong>
                        <ul style={{ marginLeft: '16px', marginTop: '4px' }}>
                          {option.features.map((feature, index) => (
                            <li key={index}>{feature}</li>
                          ))}
                        </ul>
                      </Box>
                    </SpaceBetween>
                  ),
                  description: ''
                }))}
              />
            </FormField>
          </SpaceBetween>
        </Box>

        <Alert type="info" header="GCP Agent Execution Info">
          <SpaceBetween direction="vertical" size="s">
            <Box>
              <strong>Active Engine:</strong> {frameworkOptions.find(opt => opt.value === selectedFramework)?.label}
            </Box>
          </SpaceBetween>
        </Alert>
      </SpaceBetween>
    </Modal>
  );
};

export default UserProfile;
