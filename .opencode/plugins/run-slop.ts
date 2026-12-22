import { Plugin } from "@opencode/plugin";
import { spawn } from "node:child_process";

interface RunResult {
  stdout: string;
  stderr: string;
  exitCode: number;
}

function runSloperator(filePath: string, cwd: string): Promise<RunResult> {
  return new Promise((resolve) => {
    const child = spawn("uv", ["run", "--no-active", "sloperator.py", filePath], {
      cwd,
      stdio: ["ignore", "pipe", "pipe"],
    });

    let stdout = "";
    let stderr = "";

    child.stdout.setEncoding("utf8");
    child.stderr.setEncoding("utf8");
    child.stdout.on("data", (chunk: string) => {
      stdout += chunk;
    });
    child.stderr.on("data", (chunk: string) => {
      stderr += chunk;
    });

    child.on("error", (error) => {
      resolve({
        stdout,
        stderr: stderr || error.message,
        exitCode: 1,
      });
    });

    child.on("close", (code, signal) => {
      resolve({
        stdout,
        stderr,
        exitCode: code ?? (signal ? 1 : 0),
      });
    });
  });
}

export default Plugin.define({
  id: "sloperator.run-slop",
  setup: async (ctx) => {
    await ctx.tool.transform((tools) => {
      tools.add({
        name: "run_slop",
        description:
          "Run a SlopLang file with Sloperator from the project root and return stdout, stderr, and exitCode as JSON.",
        input: {
          type: "object",
          properties: {
            path: {
              type: "string",
              description: "Path to the SlopLang file to run",
            },
          },
          required: ["path"],
          additionalProperties: false,
        },
        options: { codemode: false },
        execute: async (input) => {
          const { path } = input as { path: string };
          const result = await runSloperator(path, ctx.location.directory);
          return { content: JSON.stringify(result) };
        },
      });
    });
  },
});
