import React, { useMemo, useState } from "react";
import { BackgroundEffects } from "./components/BackgroundEffects";
import { Sidebar } from "./components/Sidebar";
import { TopBar } from "./components/TopBar";
import { NAV_ITEMS } from "./data/navigation";
import { useBackendConnection } from "./hooks/useBackendConnection";
import { useCardTilt } from "./hooks/useCardTilt";
import { useTheme } from "./hooks/useTheme";
import { CanObdMonitorPage } from "./pages/CanObdMonitorPage";
import { DemoModePage } from "./pages/DemoModePage";
import { FaultHistoryPage } from "./pages/FaultHistoryPage";
import { MotorcycleECUPage } from "./pages/MotorcycleECUPage";
import { OverviewPage } from "./pages/OverviewPage";
import { PredictiveAnalyticsPage } from "./pages/PredictiveAnalyticsPage";
import { RiderDashboardPage } from "./pages/RiderDashboardPage";
import { StagePlaceholderPage } from "./pages/StagePlaceholderPage";
import { SystemArchitecturePage } from "./pages/SystemArchitecturePage";
import { TelematicsBoxPage } from "./pages/TelematicsBoxPage";
import { VirtualHardwarePage } from "./pages/VirtualHardwarePage";
import { NavSectionId } from "./types/telemetry";

export const App: React.FC = () => {
  const [activeSection, setActiveSection] = useState<NavSectionId>("overview");
  const { theme, toggleTheme } = useTheme();
  useCardTilt();
  const {
    wsState,
    health,
    overview,
    latestPacket,
    ecuState,
    canState,
    canError,
    telematicsState,
    faultState,
    faultError,
    predictiveState,
    predictiveError,
    hardwareState,
    demoState,
    samples,
    lastRttMs,
    lastPongAt,
    apiError,
    isTestingBus,
    testVirtualBus,
    sendWsPing,
    updateEcuInputs,
    sendEcuCommand,
    sendCanControl,
    sendObdRequest,
    sendTelematicsControl,
    updateFaultThresholds,
    resetFaultThresholds,
    clearFaultHistory,
    updatePredictiveConfig,
    resetPredictiveConfig,
    clearPredictiveBuffers,
    sendDemoControl,
  } = useBackendConnection();

  const activeNavItem = useMemo(
    () => NAV_ITEMS.find((item) => item.id === activeSection) ?? NAV_ITEMS[0],
    [activeSection]
  );

  return (
    <div className="app-shell">
      <BackgroundEffects />
      <Sidebar activeSection={activeSection} onSelectSection={setActiveSection} />

      <div className="main-column">
        <TopBar
          wsState={wsState}
          latestPacket={latestPacket}
          lastRttMs={lastRttMs}
          onPingWs={sendWsPing}
          theme={theme}
          onToggleTheme={toggleTheme}
        />

        <main className="content-area">
          {activeSection === "overview" && (
            <OverviewPage
              wsState={wsState}
              health={health}
              overview={overview}
              latestPacket={latestPacket}
              samples={samples}
              lastRttMs={lastRttMs}
              lastPongAt={lastPongAt}
              apiError={apiError}
              isTestingBus={isTestingBus}
              onTestBus={testVirtualBus}
              onPingWs={sendWsPing}
            />
          )}

          {activeSection === "motorcycle-ecu" && (
            <MotorcycleECUPage
              ecuState={ecuState}
              wsState={wsState}
              onUpdateInputs={updateEcuInputs}
              onSendCommand={sendEcuCommand}
            />
          )}

          {activeSection === "can-obd-monitor" && (
            <CanObdMonitorPage
              canState={canState}
              canError={canError}
              wsState={wsState}
              onCanControl={sendCanControl}
              onSendObdRequest={sendObdRequest}
            />
          )}

          {activeSection === "telematics-box" && (
            <TelematicsBoxPage
              telematicsState={telematicsState}
              wsState={wsState}
              onTelematicsControl={sendTelematicsControl}
            />
          )}

          {activeSection === "predictive-analytics" && (
            <PredictiveAnalyticsPage
              predictiveState={predictiveState}
              predictiveError={predictiveError}
              wsState={wsState}
              onUpdateConfig={updatePredictiveConfig}
              onResetConfig={resetPredictiveConfig}
              onClearBuffers={clearPredictiveBuffers}
            />
          )}

          {activeSection === "virtual-hardware" && (
            <VirtualHardwarePage
              ecuState={ecuState}
              hardwareState={hardwareState}
              wsState={wsState}
              onUpdateInputs={updateEcuInputs}
            />
          )}

          {activeSection === "rider-dashboard" && (
            <RiderDashboardPage
              telematicsState={telematicsState}
              canState={canState}
              faultState={faultState}
              predictiveState={predictiveState}
              wsState={wsState}
            />
          )}

          {activeSection === "demo-mode" && (
            <DemoModePage
              demoState={demoState}
              ecuState={ecuState}
              canState={canState}
              telematicsState={telematicsState}
              faultState={faultState}
              predictiveState={predictiveState}
              hardwareState={hardwareState}
              wsState={wsState}
              onDemoControl={sendDemoControl}
              onUpdateInputs={updateEcuInputs}
              onSendEcuCommand={sendEcuCommand}
            />
          )}

          {activeSection === "fault-history" && (
            <FaultHistoryPage
              faultState={faultState}
              faultError={faultError}
              wsState={wsState}
              onUpdateThresholds={updateFaultThresholds}
              onResetThresholds={resetFaultThresholds}
              onClearHistory={clearFaultHistory}
            />
          )}

          {activeSection === "system-architecture" && (
            <SystemArchitecturePage
              ecuState={ecuState}
              canState={canState}
              telematicsState={telematicsState}
              faultState={faultState}
              predictiveState={predictiveState}
              hardwareState={hardwareState}
            />
          )}

          {activeSection !== "overview" &&
            activeSection !== "motorcycle-ecu" &&
            activeSection !== "can-obd-monitor" &&
            activeSection !== "telematics-box" &&
            activeSection !== "predictive-analytics" &&
            activeSection !== "virtual-hardware" &&
            activeSection !== "rider-dashboard" &&
            activeSection !== "demo-mode" &&
            activeSection !== "fault-history" &&
            activeSection !== "system-architecture" && (
              <StagePlaceholderPage
                item={activeNavItem}
                wsState={wsState}
                sequence={latestPacket?.sequence}
              />
            )}
        </main>
      </div>
    </div>
  );
};

export default App;
