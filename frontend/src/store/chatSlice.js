import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { sendChatMessage } from "../api/api";

export const sendMessage = createAsyncThunk(
  "chat/sendMessage",
  async ({ sessionId, message }) => sendChatMessage(sessionId, message)
);

const chatSlice = createSlice({
  name: "chat",
  initialState: {
    sessionId: `session-${Date.now()}`,
    messages: [], // { role: 'user' | 'assistant', content, toolCalls? }
    status: "idle",
  },
  reducers: {
    pushUserMessage(state, action) {
      state.messages.push({ role: "user", content: action.payload });
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state) => {
        state.status = "loading";
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.messages.push({
          role: "assistant",
          content: action.payload.reply,
          toolCalls: action.payload.tool_calls,
        });
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.status = "failed";
        state.messages.push({
          role: "assistant",
          content:
            "I couldn't reach the AI agent (" +
            (action.error?.message || "unknown error") +
            "). Check that GROQ_API_KEY is set on the backend.",
          isError: true,
        });
      });
  },
});

export const { pushUserMessage } = chatSlice.actions;
export default chatSlice.reducer;
