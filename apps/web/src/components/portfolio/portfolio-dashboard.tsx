import { getActivePositions } from "@/lib/turso";
import { PositionsTable } from "./positions-table";

interface PortfolioDashboardProps {
  portfolioId: number;
}

export async function PortfolioDashboard({
  portfolioId,
}: PortfolioDashboardProps) {
  const positions = await getActivePositions(portfolioId);

  return (
    <section className="rounded-lg border border-border-primary bg-bg-surface p-6">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-text-primary">
          Active Positions
        </h2>
        <span className="text-xs text-text-muted">
          {positions.length} position{positions.length !== 1 ? "s" : ""}
        </span>
      </div>
      <PositionsTable positions={positions} />
    </section>
  );
}
