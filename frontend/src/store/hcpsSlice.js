import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { fetchHCPs, seedDemoData } from "../api/api";

export const loadHCPs = createAsyncThunk("hcps/load", async () => {
  await seedDemoData().catch(() => {});
  return fetchHCPs();
});

const hcpsSlice = createSlice({
  name: "hcps",
  initialState: { items: [], status: "idle", selectedId: null },
  reducers: {
    selectHCP(state, action) {
      state.selectedId = action.payload;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(loadHCPs.pending, (state) => {
        state.status = "loading";
      })
      .addCase(loadHCPs.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.items = action.payload;
        if (!state.selectedId && action.payload.length > 0) {
          state.selectedId = action.payload[0].id;
        }
      })
      .addCase(loadHCPs.rejected, (state) => {
        state.status = "failed";
      });
  },
});

export const { selectHCP } = hcpsSlice.actions;
export default hcpsSlice.reducer;
