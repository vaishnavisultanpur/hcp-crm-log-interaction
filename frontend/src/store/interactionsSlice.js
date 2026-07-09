import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { fetchInteractions, createInteraction, updateInteraction } from "../api/api";

export const loadInteractions = createAsyncThunk(
  "interactions/load",
  async (hcpId) => fetchInteractions(hcpId)
);

export const submitInteraction = createAsyncThunk(
  "interactions/submit",
  async (payload) => createInteraction(payload)
);

export const editInteraction = createAsyncThunk(
  "interactions/edit",
  async ({ id, payload }) => updateInteraction(id, payload)
);

const interactionsSlice = createSlice({
  name: "interactions",
  initialState: { items: [], status: "idle", lastSubmitted: null },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(loadInteractions.pending, (state) => {
        state.status = "loading";
      })
      .addCase(loadInteractions.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.items = action.payload;
      })
      .addCase(submitInteraction.fulfilled, (state, action) => {
        state.items.unshift(action.payload);
        state.lastSubmitted = action.payload;
      })
      .addCase(editInteraction.fulfilled, (state, action) => {
        const idx = state.items.findIndex((i) => i.id === action.payload.id);
        if (idx !== -1) state.items[idx] = action.payload;
      });
  },
});

export default interactionsSlice.reducer;
