import { Route, Routes } from "react-router-dom";
import { Shell } from "./components/Shell";
import AccountPage from "./pages/Account";
import Funnel from "./pages/Funnel";
import Health from "./pages/Health";
import Lists from "./pages/Lists";
import Overview from "./pages/Overview";
import Quality from "./pages/Quality";

export default function App() {
  return (
    <Routes>
      <Route element={<Shell />}>
        <Route index element={<Overview />} />
        <Route path="accounts/:accountId" element={<AccountPage />} />
        <Route path="funnel" element={<Funnel />} />
        <Route path="health" element={<Health />} />
        <Route path="quality" element={<Quality />} />
        <Route path="lists" element={<Lists />} />
      </Route>
    </Routes>
  );
}
