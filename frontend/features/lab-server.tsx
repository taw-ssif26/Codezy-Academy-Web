import { api } from "@/lib/api";
import { LabExplorer } from "@/features/lab";
export async function CodezyLab() {
  const [paths, courses, projects, events] = await Promise.all([api.labPaths(), api.courses(), api.projects(), api.events()]);
  return <LabExplorer paths={paths} courses={courses} projects={projects} events={events} />;
}
