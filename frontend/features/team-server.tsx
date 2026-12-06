import { api } from "@/lib/api";
import { TeamShowcase } from "@/features/team";
export async function MeetTheTeam() {
  const members = (await api.team()).sort((a, b) => a.order - b.order);
  return <TeamShowcase members={members} />;
}
