import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { EnrollButton } from "./enroll";
const mocks = vi.hoisted(() => ({ push: vi.fn(), refresh: vi.fn() }));
vi.mock("next/navigation", () => ({useRouter: () => mocks}));
afterEach(() => { cleanup(); vi.unstubAllGlobals(); });
describe("free enrollment", () => {
  it("asks anonymous users to sign in instead of pretending enrollment succeeded", async () => {
    vi.stubGlobal("fetch",vi.fn().mockResolvedValue({status:401,ok:false}));
    render(<EnrollButton slug="python-foundations" />);
    await userEvent.click(screen.getByRole("button",{name:"Enroll for free"}));
    expect(await screen.findByRole("link",{name:"sign in"})).toBeTruthy();
    expect(mocks.push).not.toHaveBeenCalled();
  });
  it("navigates only after the server confirms enrollment", async () => {
    vi.stubGlobal("fetch",vi.fn().mockResolvedValue({status:200,ok:true,json:async()=>({data:{enrolled:true}})}));
    render(<EnrollButton slug="python-foundations" />);
    await userEvent.click(screen.getByRole("button",{name:"Enroll for free"}));
    await waitFor(()=>expect(mocks.push).toHaveBeenCalledWith("/learn/python-foundations"));
  });
  it("shows an error when the server rejects enrollment", async () => {
    vi.stubGlobal("fetch",vi.fn().mockResolvedValue({status:409,ok:false,json:async()=>({error:{message:"Enrollment unavailable"}})}));
    render(<EnrollButton slug="python-foundations" />);
    await userEvent.click(screen.getByRole("button",{name:"Enroll for free"}));
    expect((await screen.findByRole("alert")).textContent).toContain("Enrollment unavailable");
    expect(mocks.push).not.toHaveBeenCalled();
  });
});
