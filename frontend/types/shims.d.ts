declare module "react";
declare module "react-dom";
declare module "next";
declare module "@tanstack/react-query";
declare module "axios";

declare module "@google-ai/generative-ai-adk-web" {
  type AgentOptions = {
    agentName: string;
    baseUrl?: string;
  };

  export function createAgentController(options: AgentOptions): Promise<void>;
}

declare const process: {
  env: Record<string, string | undefined>;
};

