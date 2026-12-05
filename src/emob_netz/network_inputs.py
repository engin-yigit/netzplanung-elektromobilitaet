"""Select residential inputs from the SimBench network."""
import networkx as nx
import pandapower.topology as top
import simbench as sb


def residential_candidates(net=None):
    """Find the active residential buses and assign them to transformer feeders."""
    if net is None:
        net = sb.get_simbench_net('1-LV-rural2--0-sw')
    graph = top.create_nxgraph(net, include_trafos=False, respect_switches=True, multi=False)
    root = int(net.trafo.lv_bus.iloc[0])
    component = graph.subgraph(nx.node_connected_component(graph, root))
    if not nx.is_tree(component):
        raise ValueError("Feeder assignment requires a radial low-voltage network")
    h0 = net.load[net.load.in_service & net.load.profile.str.startswith('H0')]
    rows = []
    for bus, loads in h0.groupby('bus', sort=True):
        if not net.bus.at[bus, 'in_service'] or net.bus.at[bus, 'vn_kv'] != .4:
            raise ValueError("Household bus is outside the active low-voltage network")
        path = nx.shortest_path(component, root, int(bus))
        rows.append({'bus': int(bus), 'bus_name': net.bus.at[bus, 'name'],
                     'source_load_ids': [int(x) for x in loads.index],
                     'source_profiles': loads.profile.tolist(),
                     'residential_load_elements': len(loads),
                     'nominal_residential_kw': float(loads.p_mw.sum()*1000),
                     'distance_from_trafo_km': float(nx.shortest_path_length(component, root, int(bus), weight='weight')),
                     'feeder_first_bus': int(path[1]) if len(path)>1 else root,
                     'household_count': None, 'assigned_ev_count': None})
    return rows
