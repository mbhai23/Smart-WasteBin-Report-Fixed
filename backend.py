"""Smart WasteBin AI algorithm backend extracted from the verified project notebook.
Algorithm cells 0-22 are preserved without changing their implementations.
"""


# ===== Original notebook cell 0 =====

# ==========================================
# SMART WASTEBIN
# PROJECT SETUP
# ==========================================

import math
import time
import copy
import random

print("Smart WasteBin Project Initialized!")
print("Python environment is ready.")


# ===== Original notebook cell 1 =====


# ============================================================
# SMART WASTEBIN
# MODULE 01: SECTOR F-10 THEORETICAL DATASET
# ============================================================

# IMPORTANT:
# This is a theoretical model inspired by Islamabad's F-10 sector.
# It is NOT the actual road map or official CDA collection data.
# All coordinates, road distances and waste quantities are simulated.


# ============================================================
# 1. SECTOR INFORMATION
# ============================================================

SECTOR_INFO = {
    "city": "Islamabad",
    "sector": "F-10",
    "name": "Sector F-10, Islamabad",
    "model_type": "Theoretical Simulation",
    "is_live_map": False,
    "is_official_cda_data": False,
    "sub_sectors": [
        "F-10/1",
        "F-10/2",
        "F-10/3",
        "F-10/4"
    ],
    "commercial_area": "F-10 Markaz"
}


# ============================================================
# 2. ROAD NETWORK NODES
# ============================================================

# The theoretical network contains 4 rows and 6 columns.
# Each node represents a road intersection.
#
# Coordinates are in kilometres.
# The arrangement is a simplified schematic, not actual GPS data.

NODES = {}

ROWS = [1, 2, 3, 4]
COLUMNS = ["A", "B", "C", "D", "E", "F"]

for row in ROWS:

    for column_number in range(1, 7):

        column = COLUMNS[column_number - 1]

        node_id = "F" + str(row) + column

        x = (column_number - 1) * 1.2
        y = (row - 1) * 1.2

        # Assign theoretical sub-sector areas.

        if row <= 2 and column_number <= 3:
            sub_sector = "F-10/1"

        elif row <= 2 and column_number >= 4:
            sub_sector = "F-10/2"

        elif row >= 3 and column_number <= 3:
            sub_sector = "F-10/3"

        else:
            sub_sector = "F-10/4"

        # Mark the central commercial corridor.

        if column in ["C", "D"]:
            area = "F-10 Markaz Corridor"
        else:
            area = sub_sector

        NODES[node_id] = {
            "x": x,
            "y": y,
            "name": "Intersection " + node_id,
            "sub_sector": sub_sector,
            "area": area
        }


# ============================================================
# 3. ROAD NETWORK EDGES
# ============================================================

# Each road connects two intersections.
# All roads have fixed simulated distances.
#
# Road distances are slightly greater than straight-line
# distances between connected nodes.
#
# This is important for our future A* heuristic.

ROAD_DATA = []

road_number = 1

# -------------------------
# HORIZONTAL ROADS
# -------------------------

for row in ROWS:

    for column_number in range(1, 6):

        start_column = COLUMNS[column_number - 1]
        end_column = COLUMNS[column_number]

        start_node = "F" + str(row) + start_column
        end_node = "F" + str(row) + end_column

        # Main roads along the outer boundaries.

        if row == 1 or row == 4:
            road_type = "main"

        else:
            road_type = "secondary"

        ROAD_DATA.append((
            "R" + str(road_number).zfill(2),
            start_node,
            end_node,
            1.3,
            road_type
        ))

        road_number = road_number + 1


# -------------------------
# VERTICAL ROADS
# -------------------------

for row in range(1, 4):

    for column_number in range(1, 7):

        column = COLUMNS[column_number - 1]

        start_node = "F" + str(row) + column
        end_node = "F" + str(row + 1) + column

        # Outer boundary roads.

        if column_number == 1 or column_number == 6:
            road_type = "main"

        else:
            road_type = "secondary"

        ROAD_DATA.append((
            "R" + str(road_number).zfill(2),
            start_node,
            end_node,
            1.3,
            road_type
        ))

        road_number = road_number + 1


# Convert road data into dictionaries.

ROADS = []

for road in ROAD_DATA:

    road_dictionary = {
        "id": road[0],
        "from": road[1],
        "to": road[2],
        "distance": road[3],
        "road_type": road[4]
    }

    ROADS.append(road_dictionary)


# ============================================================
# 4. ROAD SPEED ASSUMPTIONS
# ============================================================

# Fixed estimated speeds in kilometres per hour.
# These are assumptions, not live traffic information.

ROAD_SPEEDS = {
    "main": 35,
    "secondary": 25
}


# ============================================================
# 5. THEORETICAL MAP LANDMARKS
# ============================================================

# These landmarks are for visual representation only.
# They do not claim actual geographical positions.

LANDMARKS = {

    "F-10 Markaz": {
        "node": "F2C",
        "type": "commercial_area"
    },

    "Central Green Area": {
        "node": "F2D",
        "type": "green_space"
    },

    "Northern Residential Area": {
        "node": "F1B",
        "type": "residential"
    },

    "Southern Residential Area": {
        "node": "F4E",
        "type": "residential"
    }
}


# ============================================================
# 6. DEPOT
# ============================================================

# Exactly one starting location.

DEPOT = {
    "name": "F-10 Waste Collection Depot",
    "node": "F1A"
}


# ============================================================
# 7. TRANSFER STATION
# ============================================================

# Exactly one final destination.

TRANSFER_STATION = {
    "name": "F-10 Waste Transfer Station",
    "node": "F4F"
}


# ============================================================
# 8. COLLECTION BINS
# ============================================================

# Exactly 12 theoretical collection points.
# Waste quantities are simulated and measured in kilograms.

COLLECTION_BINS = {

    # F-10/1

    "B1": {
        "node": "F1B",
        "waste": 90,
        "sub_sector": "F-10/1"
    },

    "B2": {
        "node": "F2A",
        "waste": 110,
        "sub_sector": "F-10/1"
    },

    "B3": {
        "node": "F2B",
        "waste": 95,
        "sub_sector": "F-10/1"
    },

    # F-10/2

    "B4": {
        "node": "F1E",
        "waste": 120,
        "sub_sector": "F-10/2"
    },

    "B5": {
        "node": "F1F",
        "waste": 100,
        "sub_sector": "F-10/2"
    },

    "B6": {
        "node": "F2E",
        "waste": 115,
        "sub_sector": "F-10/2"
    },

    # F-10/3

    "B7": {
        "node": "F3A",
        "waste": 105,
        "sub_sector": "F-10/3"
    },

    "B8": {
        "node": "F3B",
        "waste": 125,
        "sub_sector": "F-10/3"
    },

    "B9": {
        "node": "F4A",
        "waste": 90,
        "sub_sector": "F-10/3"
    },

    # F-10/4

    "B10": {
        "node": "F3E",
        "waste": 110,
        "sub_sector": "F-10/4"
    },

    "B11": {
        "node": "F3F",
        "waste": 100,
        "sub_sector": "F-10/4"
    },

    "B12": {
        "node": "F4E",
        "waste": 120,
        "sub_sector": "F-10/4"
    }
}


# ============================================================
# 9. TRUCK INFORMATION
# ============================================================

TRUCK = {
    "truck_id": "TRUCK-01",
    "capacity_kg": 1500,
    "number_of_trucks": 1
}


# ============================================================
# 10. COLLECTION RUN
# ============================================================

COLLECTION_RUN = {
    "run_id": "RUN-01",
    "truck_id": "TRUCK-01",
    "start_node": DEPOT["node"],
    "end_node": TRANSFER_STATION["node"]
}


# ============================================================
# 11. CALCULATE TOTAL WASTE
# ============================================================

def calculate_total_waste():

    total_waste = 0

    for bin_id in COLLECTION_BINS:

        total_waste = total_waste + COLLECTION_BINS[bin_id]["waste"]

    return total_waste


# ============================================================
# 12. CALCULATE ROAD TRAVEL TIME
# ============================================================

def road_travel_time_minutes(road):

    distance = road["distance"]

    speed = ROAD_SPEEDS[road["road_type"]]

    travel_time = (distance / speed) * 60

    return travel_time


# ============================================================
# 13. BUILD GRAPH USING ADJACENCY LIST
# ============================================================

# Create an empty adjacency list for every node.
# Add each road in both directions.

def build_graph():

    graph = {}

    for node in NODES:

        graph[node] = []

    for road in ROADS:

        start_node = road["from"]
        end_node = road["to"]

        graph[start_node].append({
            "node": end_node,
            "road_id": road["id"],
            "distance": road["distance"],
            "travel_time": road_travel_time_minutes(road)
        })

        graph[end_node].append({
            "node": start_node,
            "road_id": road["id"],
            "distance": road["distance"],
            "travel_time": road_travel_time_minutes(road)
        })

    return graph


# ============================================================
# 14. FIND A ROAD USING ITS ID
# ============================================================

def get_road(road_id):

    for road in ROADS:

        if road["id"] == road_id:

            return road

    return None


# ============================================================
# 15. VALIDATE NETWORK AND PROJECT DATA
# ============================================================

def validate_network():

    problems = []

    # Check number of collection points.

    if len(COLLECTION_BINS) < 10 or len(COLLECTION_BINS) > 20:
        problems.append("Collection points must be between 10 and 20")

    # Check road connections.

    road_ids = []

    for road in ROADS:

        if road["id"] in road_ids:
            problems.append("Duplicate road ID: " + road["id"])

        road_ids.append(road["id"])

        if road["from"] not in NODES:
            problems.append("Invalid starting node: " + road["id"])

        if road["to"] not in NODES:
            problems.append("Invalid ending node: " + road["id"])

        if road["distance"] <= 0:
            problems.append("Invalid road distance: " + road["id"])

        if road["road_type"] not in ROAD_SPEEDS:
            problems.append("Invalid road type: " + road["id"])

    # Check collection bins.

    for bin_id in COLLECTION_BINS:

        bin_data = COLLECTION_BINS[bin_id]

        if bin_data["node"] not in NODES:
            problems.append("Invalid node for bin: " + bin_id)

        if bin_data["waste"] <= 0:
            problems.append("Invalid waste quantity: " + bin_id)

    # Check depot.

    if DEPOT["node"] not in NODES:
        problems.append("Invalid depot location")

    # Check transfer station.

    if TRANSFER_STATION["node"] not in NODES:
        problems.append("Invalid transfer station location")

    # Check truck capacity.

    total_waste = calculate_total_waste()

    if total_waste > TRUCK["capacity_kg"]:
        problems.append("Truck capacity exceeded")

    # Check collection run.

    if COLLECTION_RUN["truck_id"] != TRUCK["truck_id"]:
        problems.append("Invalid truck in collection run")

    if COLLECTION_RUN["start_node"] != DEPOT["node"]:
        problems.append("Invalid collection run starting point")

    if COLLECTION_RUN["end_node"] != TRANSFER_STATION["node"]:
        problems.append("Invalid collection run destination")

    # Check that every node has a road connection.

    graph = build_graph()

    for node in graph:

        if len(graph[node]) == 0:
            problems.append("Node has no road connection: " + node)

    return problems


# ============================================================
# 16. CREATE THE GRAPH
# ============================================================

GRAPH = build_graph()


# ============================================================
# 17. MODULE 01 TESTING
# ============================================================

problems = validate_network()

print("================================================")
print("       SMART WASTEBIN - MODULE 01")
print("================================================")

if len(problems) == 0:

    print("Network Validation: PASS")

else:

    print("Network Validation: FAILED")

    for problem in problems:
        print("-", problem)


print("\n--- SECTOR INFORMATION ---")

print("City:", SECTOR_INFO["city"])
print("Sector:", SECTOR_INFO["sector"])
print("Model:", SECTOR_INFO["model_type"])
print("Live Map:", SECTOR_INFO["is_live_map"])
print("Official CDA Data:", SECTOR_INFO["is_official_cda_data"])


print("\n--- ROAD NETWORK ---")

print("Total Nodes:", len(NODES))
print("Total Roads:", len(ROADS))


print("\n--- SECTOR AREAS ---")

for sub_sector in SECTOR_INFO["sub_sectors"]:

    print("-", sub_sector)

print("-", SECTOR_INFO["commercial_area"])


print("\n--- COLLECTION INFORMATION ---")

print("Total Collection Bins:", len(COLLECTION_BINS))

total_waste = calculate_total_waste()

print("Total Assigned Waste:", total_waste, "kg")


print("\n--- TRUCK INFORMATION ---")

print("Truck ID:", TRUCK["truck_id"])
print("Truck Capacity:", TRUCK["capacity_kg"], "kg")

remaining_capacity = TRUCK["capacity_kg"] - total_waste

print("Remaining Capacity:", remaining_capacity, "kg")


print("\n--- DEPOT AND TRANSFER STATION ---")

print("Starting Depot:", DEPOT["name"], "-", DEPOT["node"])

print(
    "Transfer Station:",
    TRANSFER_STATION["name"],
    "-",
    TRANSFER_STATION["node"]
)


print("\n--- COLLECTION RUN ---")

print("Run ID:", COLLECTION_RUN["run_id"])
print("Number of Trucks:", TRUCK["number_of_trucks"])
print("Starting Node:", COLLECTION_RUN["start_node"])
print("Ending Node:", COLLECTION_RUN["end_node"])


print("\n--- GRAPH CREATION ---")

print("Graph Created Successfully!")

print("Example Connections from F1A:")

for connection in GRAPH["F1A"]:

    print(
        connection["node"],
        "| Road:", connection["road_id"],
        "| Distance:", connection["distance"], "km"
    )


print("\n================================================")
print("          MODULE 01 TEST COMPLETED")
print("================================================")



# ===== Original notebook cell 2 =====


# ============================================================
# SMART WASTEBIN
# MODULE 02: GRAPH REPRESENTATION AND TESTING
# ============================================================


# ============================================================
# 1. DISPLAY GRAPH CONNECTIONS
# ============================================================

print("==============================================")
print("       MODULE 02 - GRAPH REPRESENTATION")
print("==============================================")


for node in GRAPH:

    print("\nNode:", node)

    for connection in GRAPH[node]:

        print(
            "  Connected to:", connection["node"],
            "| Road:", connection["road_id"],
            "| Distance:", connection["distance"], "km",
            "| Travel Time:",
            round(connection["travel_time"], 2), "minutes"
        )


# ============================================================
# 2. DISPLAY NEIGHBOURS OF A SELECTED NODE
# ============================================================

def display_neighbours(node):

    if node not in GRAPH:

        print("Node does not exist!")

        return

    print("\nNeighbours of", node, ":")

    for connection in GRAPH[node]:

        print(
            connection["node"],
            "- Road:", connection["road_id"],
            "- Distance:", connection["distance"], "km"
        )


# Test using our depot node.

display_neighbours(DEPOT["node"])


# ============================================================
# 3. COUNT GRAPH CONNECTIONS
# ============================================================

total_nodes = len(GRAPH)

total_road_entries = 0

for node in GRAPH:

    total_road_entries = total_road_entries + len(GRAPH[node])


# Each undirected road is stored twice:
# Once from A to B and once from B to A.

total_unique_roads = total_road_entries // 2


print("\n--- GRAPH STATISTICS ---")

print("Total Nodes:", total_nodes)

print("Total Adjacency Entries:", total_road_entries)

print("Total Unique Roads:", total_unique_roads)


# ============================================================
# 4. CHECK BIDIRECTIONAL ROAD CONNECTIONS
# ============================================================

def check_bidirectional_connections():

    problems = []

    for road in ROADS:

        start_node = road["from"]
        end_node = road["to"]
        road_id = road["id"]

        forward_found = False
        backward_found = False

        # Check connection from start to end.

        for connection in GRAPH[start_node]:

            if (
                connection["node"] == end_node
                and connection["road_id"] == road_id
            ):

                forward_found = True

        # Check connection from end to start.

        for connection in GRAPH[end_node]:

            if (
                connection["node"] == start_node
                and connection["road_id"] == road_id
            ):

                backward_found = True

        if not forward_found:

            problems.append(
                "Missing forward connection: " + road_id
            )

        if not backward_found:

            problems.append(
                "Missing backward connection: " + road_id
            )

    return problems


# ============================================================
# 5. CHECK FOR ISOLATED NODES
# ============================================================

def check_isolated_nodes():

    isolated_nodes = []

    for node in GRAPH:

        if len(GRAPH[node]) == 0:

            isolated_nodes.append(node)

    return isolated_nodes


# ============================================================
# 6. DISPLAY ROAD INFORMATION
# ============================================================

def display_road_information(road_id):

    road = get_road(road_id)

    if road is None:

        print("Road not found!")

        return

    print("\nRoad Information:")

    print("Road ID:", road["id"])

    print("Starting Node:", road["from"])

    print("Ending Node:", road["to"])

    print("Distance:", road["distance"], "km")

    print("Road Type:", road["road_type"])

    print(
        "Estimated Travel Time:",
        round(road_travel_time_minutes(road), 2),
        "minutes"
    )


# Test a road.

display_road_information("R01")


# ============================================================
# 7. FINAL GRAPH VALIDATION
# ============================================================

bidirectional_problems = check_bidirectional_connections()

isolated_nodes = check_isolated_nodes()

print("\n==============================================")
print("             GRAPH TEST RESULTS")
print("==============================================")


# Check node count.

if total_nodes == 24:

    print("Node Count: PASS")

else:

    print("Node Count: FAILED")


# Check road count.

if total_unique_roads == 38:

    print("Road Count: PASS")

else:

    print("Road Count: FAILED")


# Check adjacency entries.

if total_road_entries == 76:

    print("Adjacency Entries: PASS")

else:

    print("Adjacency Entries: FAILED")


# Check bidirectional connections.

if len(bidirectional_problems) == 0:

    print("Bidirectional Connections: PASS")

else:

    print("Bidirectional Connections: FAILED")

    for problem in bidirectional_problems:

        print("-", problem)


# Check isolated nodes.

if len(isolated_nodes) == 0:

    print("Isolated Nodes: PASS")

else:

    print("Isolated Nodes: FAILED")

    print("Isolated Nodes:", isolated_nodes)


# Final result.

if (
    total_nodes == 24
    and total_unique_roads == 38
    and total_road_entries == 76
    and len(bidirectional_problems) == 0
    and len(isolated_nodes) == 0
):

    print("\nGRAPH VALIDATION: SUCCESS")

else:

    print("\nGRAPH VALIDATION: FAILED")


print("==============================================")
print("       MODULE 02 TEST COMPLETED")
print("==============================================")



# ===== Original notebook cell 3 =====


# ============================================================
# SMART WASTEBIN
# MODULE 03: BREADTH FIRST SEARCH (BFS)
# ============================================================


# ============================================================
# 1. ACTION SEQUENCE FUNCTION
# ============================================================

# This function reconstructs the path using parent information.
# It starts from the goal and follows parents back to the start.

def actionSequence(parent, start, goal):

    path = []

    current_node = goal

    while current_node != start:

        path.append(current_node)

        current_node = parent[current_node]

    path.append(start)

    path.reverse()

    return path


# ============================================================
# 2. BREADTH FIRST SEARCH FUNCTION
# ============================================================

def BFS(graph, start, goal):

    # Check whether starting and goal nodes exist.

    if start not in graph or goal not in graph:

        print("Starting node or goal node does not exist.")

        return None

    # Initialize queue.

    queue = []

    # Initialize visited dictionary.

    visited = {}

    # Initialize parent dictionary.

    parent = {}

    # Initialize level dictionary.

    level = {}

    # Store traversal order.

    traversal_order = []

    # Mark all nodes as not visited.

    for node in graph:

        visited[node] = False

    # Insert starting node into queue.

    queue.append(start)

    # Mark starting node as visited.

    visited[start] = True

    # Starting node has no parent.

    parent[start] = None

    # Starting node has level zero.

    level[start] = 0

    # ========================================================
    # BFS MAIN LOOP
    # ========================================================

    while len(queue) > 0:

        # Remove the first node from queue.

        current_node = queue.pop(0)

        # Store the node in traversal order.

        traversal_order.append(current_node)

        # Stop when the goal is reached.

        if current_node == goal:

            break

        # Explore all neighbours of current node.

        for connection in graph[current_node]:

            neighbour = connection["node"]

            # Check whether neighbour is visited.

            if visited[neighbour] == False:

                # Insert neighbour into queue.

                queue.append(neighbour)

                # Mark neighbour as visited.

                visited[neighbour] = True

                # Store parent of neighbour.

                parent[neighbour] = current_node

                # Calculate level of neighbour.

                level[neighbour] = level[current_node] + 1

    # ========================================================
    # CHECK WHETHER GOAL WAS REACHED
    # ========================================================

    if visited[goal] == False:

        return {
            "path": None,
            "traversal_order": traversal_order,
            "level": level,
            "parent": parent
        }

    # Reconstruct final path.

    path = actionSequence(parent, start, goal)

    # Return BFS results.

    return {
        "path": path,
        "traversal_order": traversal_order,
        "level": level,
        "parent": parent
    }


# ============================================================
# 3. RUN BFS ON OUR F-10 ROAD NETWORK
# ============================================================

start_node = DEPOT["node"]

goal_node = TRANSFER_STATION["node"]

bfs_result = BFS(GRAPH, start_node, goal_node)


# ============================================================
# 4. DISPLAY BFS RESULTS
# ============================================================

print("================================================")
print("       SMART WASTEBIN - BFS RESULTS")
print("================================================")

print("\nStarting Node:", start_node)

print("Goal Node:", goal_node)


if bfs_result is not None:

    if bfs_result["path"] is not None:

        print("\n--- TRAVERSAL ORDER ---")

        print(bfs_result["traversal_order"])

        print("\n--- BFS PATH ---")

        print(" -> ".join(bfs_result["path"]))

        print("\n--- PATH INFORMATION ---")

        print("Total Nodes in Path:", len(bfs_result["path"]))

        print(
            "Total Road Segments:",
            len(bfs_result["path"]) - 1
        )

        print(
            "Path Levels:",
            len(bfs_result["path"]) - 1
        )

        print("\n--- NODE LEVELS ---")

        for node in bfs_result["level"]:

            print(
                node,
                ": Level",
                bfs_result["level"][node]
            )

    else:

        print("\nNo path found between the selected nodes.")


print("\n================================================")
print("          BFS TEST COMPLETED")
print("================================================")



# ===== Original notebook cell 4 =====


# ============================================================
# SMART WASTEBIN
# MODULE 04: DEPTH FIRST SEARCH (DFS)
# ============================================================


# ============================================================
# 1. ACTION SEQUENCE FUNCTION
# ============================================================

def DFS_actionSequence(parent, start, goal):

    path = []

    current_node = goal

    while current_node != start:

        path.append(current_node)

        current_node = parent[current_node]

    path.append(start)

    path.reverse()

    return path


# ============================================================
# 2. DEPTH FIRST SEARCH FUNCTION
# ============================================================

def DFS(graph, start, goal):

    # Check whether nodes exist.

    if start not in graph or goal not in graph:

        print("Starting node or goal node does not exist.")

        return None

    # Initialize stack.

    stack = []

    # Initialize visited dictionary.

    visited = {}

    # Initialize parent dictionary.

    parent = {}

    # Store traversal order.

    traversal_order = []

    # Mark all nodes as not visited.

    for node in graph:

        visited[node] = False

    # Insert starting node into stack.

    stack.append(start)

    # Mark starting node as visited.

    visited[start] = True

    # Starting node has no parent.

    parent[start] = None

    # ========================================================
    # DFS MAIN LOOP
    # ========================================================

    while len(stack) > 0:

        # Remove the last inserted node from stack.

        current_node = stack.pop()

        # Store the node in traversal order.

        traversal_order.append(current_node)

        # Check whether goal is reached.

        if current_node == goal:

            break

        # Explore neighbouring nodes.

        for connection in reversed(graph[current_node]):

            neighbour = connection["node"]

            # Check whether neighbour is visited.

            if visited[neighbour] == False:

                # Insert neighbour into stack.

                stack.append(neighbour)

                # Mark neighbour as visited.

                visited[neighbour] = True

                # Store parent information.

                parent[neighbour] = current_node

    # ========================================================
    # CHECK WHETHER GOAL WAS REACHED
    # ========================================================

    if visited[goal] == False or goal not in traversal_order:

        return {
            "path": None,
            "traversal_order": traversal_order,
            "parent": parent
        }

    # Reconstruct final path.

    path = DFS_actionSequence(parent, start, goal)

    # Return DFS results.

    return {
        "path": path,
        "traversal_order": traversal_order,
        "parent": parent
    }


# ============================================================
# 3. RUN DFS ON OUR F-10 ROAD NETWORK
# ============================================================

start_node = DEPOT["node"]

goal_node = TRANSFER_STATION["node"]

dfs_result = DFS(GRAPH, start_node, goal_node)


# ============================================================
# 4. DISPLAY DFS RESULTS
# ============================================================

print("================================================")
print("       SMART WASTEBIN - DFS RESULTS")
print("================================================")

print("\nStarting Node:", start_node)

print("Goal Node:", goal_node)


if dfs_result is not None:

    if dfs_result["path"] is not None:

        print("\n--- TRAVERSAL ORDER ---")

        print(dfs_result["traversal_order"])

        print("\n--- DFS PATH ---")

        print(" -> ".join(dfs_result["path"]))

        print("\n--- PATH INFORMATION ---")

        print("Total Nodes in Path:", len(dfs_result["path"]))

        print(
            "Total Road Segments:",
            len(dfs_result["path"]) - 1
        )

    else:

        print("\nNo path found between the selected nodes.")


print("\n================================================")
print("          DFS TEST COMPLETED")
print("================================================")



# ===== Original notebook cell 5 =====


# ============================================================
# SMART WASTEBIN
# MODULE 05: ITERATIVE DEEPENING DEPTH FIRST SEARCH (IDDFS)
# ============================================================


# ============================================================
# 1. DEPTH LIMITED SEARCH (DLS)
# ============================================================

def depth_limited_search(graph, current, goal, limit, path, visited_order):

    # Store the currently visited node.

    visited_order.append(current)

    # Check whether the goal is reached.

    if current == goal:

        return path.copy()

    # Stop searching if depth limit is reached.

    if limit == 0:

        return None

    # Explore neighbouring nodes.

    for connection in graph[current]:

        neighbour = connection["node"]

        # Avoid revisiting a node already in the current path.
        # This prevents infinite loops in our road network.

        if neighbour not in path:

            # Add neighbour to current path.

            path.append(neighbour)

            # Continue searching with a reduced depth limit.

            result = depth_limited_search(
                graph,
                neighbour,
                goal,
                limit - 1,
                path,
                visited_order
            )

            # If goal is found, return the solution.

            if result is not None:

                return result

            # Backtrack if goal is not found.

            path.pop()

    return None


# ============================================================
# 2. ITERATIVE DEEPENING DEPTH FIRST SEARCH (IDDFS)
# ============================================================

def IDDFS(graph, start, goal):

    # Check whether nodes exist.

    if start not in graph or goal not in graph:

        print("Starting node or goal node does not exist.")

        return None

    # Start with depth zero.

    depth = 0

    # Store results of each depth iteration.

    depth_results = []

    # A simple path in a graph with V nodes cannot have
    # more than V - 1 edges.

    maximum_depth = len(graph) - 1

    # Repeat depth-limited search.

    while depth <= maximum_depth:

        # Start a fresh path for every depth limit.

        path = [start]

        # Store nodes visited during this iteration.

        visited_order = []

        # Perform depth-limited search.

        result = depth_limited_search(
            graph,
            start,
            goal,
            depth,
            path,
            visited_order
        )

        # Store iteration information.

        depth_results.append({
            "depth_limit": depth,
            "visited_order": visited_order,
            "path": result
        })

        # Check whether goal is found.

        if result is not None:

            return {
                "path": result,
                "depth_results": depth_results,
                "final_depth": depth
            }

        # Increase depth limit.

        depth = depth + 1

    # Return if no path exists within the maximum depth.

    return {
        "path": None,
        "depth_results": depth_results,
        "final_depth": None
    }


# ============================================================
# 3. RUN IDDFS ON OUR F-10 ROAD NETWORK
# ============================================================

start_node = DEPOT["node"]

goal_node = TRANSFER_STATION["node"]

iddfs_result = IDDFS(GRAPH, start_node, goal_node)


# ============================================================
# 4. DISPLAY IDDFS RESULTS
# ============================================================

print("================================================")
print("       SMART WASTEBIN - IDDFS RESULTS")
print("================================================")

print("\nStarting Node:", start_node)

print("Goal Node:", goal_node)


if iddfs_result is not None:

    # Display each depth iteration.

    print("\n--- DEPTH ITERATIONS ---")

    for iteration in iddfs_result["depth_results"]:

        print(
            "\nDepth Limit:",
            iteration["depth_limit"]
        )

        print(
            "Visited Nodes:",
            iteration["visited_order"]
        )

        if iteration["path"] is None:

            print("Goal not found at this depth.")

        else:

            print("Goal found at this depth.")

    # Display final solution.

    if iddfs_result["path"] is not None:

        print("\n--- FINAL IDDFS PATH ---")

        print(" -> ".join(iddfs_result["path"]))

        print("\n--- PATH INFORMATION ---")

        print("Total Nodes in Path:", len(iddfs_result["path"]))

        print(
            "Total Road Segments:",
            len(iddfs_result["path"]) - 1
        )

        print(
            "Final Depth Limit:",
            iddfs_result["final_depth"]
        )

    else:

        print("\nNo path found between the selected nodes.")


print("\n================================================")
print("          IDDFS TEST COMPLETED")
print("================================================")



# ===== Original notebook cell 6 =====


# ============================================================
# SMART WASTEBIN
# MODULE 06: UNIFORM COST SEARCH (UCS)
# ============================================================


# ============================================================
# 1. FIND THE NODE WITH MINIMUM COST
# ============================================================

# This function performs the pop operation of our
# priority queue using a dictionary.

def minimum_cost_node(frontier):

    minimum_node = None

    minimum_cost = float("inf")

    for node in frontier:

        current_cost = frontier[node]["cost"]

        if current_cost < minimum_cost:

            minimum_cost = current_cost

            minimum_node = node

    return minimum_node


# ============================================================
# 2. ACTION SEQUENCE FUNCTION
# ============================================================

def UCS_actionSequence(parent, start, goal):

    path = []

    current_node = goal

    while current_node != start:

        path.append(current_node)

        current_node = parent[current_node]

    path.append(start)

    path.reverse()

    return path


# ============================================================
# 3. UNIFORM COST SEARCH FUNCTION
# ============================================================

def UCS(graph, start, goal):

    # Check whether nodes exist.

    if start not in graph or goal not in graph:

        print("Starting node or goal node does not exist.")

        return None

    # Initialize frontier.

    # Each entry stores:
    # Parent node and cumulative path cost.

    frontier = {}

    # Initialize explored list.

    explored = []

    # Initialize parent dictionary.

    parent = {}

    # Store traversal order.

    traversal_order = []

    # Insert starting node into frontier.

    frontier[start] = {
        "parent": None,
        "cost": 0
    }

    parent[start] = None

    # ========================================================
    # UCS MAIN LOOP
    # ========================================================

    while len(frontier) > 0:

        # Select the node with minimum cumulative cost.

        current_node = minimum_cost_node(frontier)

        # Get its cumulative cost.

        current_cost = frontier[current_node]["cost"]

        # Remove the selected node from frontier.

        del frontier[current_node]

        # Store node in traversal order.

        traversal_order.append(current_node)

        # Check whether goal is reached.

        if current_node == goal:

            path = UCS_actionSequence(
                parent,
                start,
                goal
            )

            return {
                "path": path,
                "total_cost": current_cost,
                "traversal_order": traversal_order,
                "explored": explored,
                "parent": parent
            }

        # Add current node to explored list.

        explored.append(current_node)

        # Explore neighbouring nodes.

        for connection in graph[current_node]:

            neighbour = connection["node"]

            road_cost = connection["distance"]

            # Calculate cumulative cost.

            new_cost = current_cost + road_cost

            # Ignore nodes already explored.
            # With non-negative road costs, their optimal
            # cost has already been finalized.

            if neighbour not in explored:

                # Check whether neighbour is already
                # present in the frontier.

                if neighbour not in frontier:

                    # Insert new node into frontier.

                    frontier[neighbour] = {
                        "parent": current_node,
                        "cost": new_cost
                    }

                    parent[neighbour] = current_node

                else:

                    # Update if a cheaper path is found.

                    if new_cost < frontier[neighbour]["cost"]:

                        frontier[neighbour] = {
                            "parent": current_node,
                            "cost": new_cost
                        }

                        parent[neighbour] = current_node

    # Return if goal is unreachable.

    return {
        "path": None,
        "total_cost": float("inf"),
        "traversal_order": traversal_order,
        "explored": explored,
        "parent": parent
    }


# ============================================================
# 4. RUN UCS ON OUR F-10 ROAD NETWORK
# ============================================================

start_node = DEPOT["node"]

goal_node = TRANSFER_STATION["node"]

ucs_result = UCS(GRAPH, start_node, goal_node)


# ============================================================
# 5. DISPLAY UCS RESULTS
# ============================================================

print("================================================")
print("       SMART WASTEBIN - UCS RESULTS")
print("================================================")

print("\nStarting Node:", start_node)

print("Goal Node:", goal_node)


if ucs_result is not None:

    if ucs_result["path"] is not None:

        print("\n--- UCS PATH ---")

        print(" -> ".join(ucs_result["path"]))

        print("\n--- PATH INFORMATION ---")

        print("Total Nodes in Path:", len(ucs_result["path"]))

        print(
            "Total Road Segments:",
            len(ucs_result["path"]) - 1
        )

        print(
            "Total Distance:",
            round(ucs_result["total_cost"], 2),
            "km"
        )

        print("\n--- TRAVERSAL ORDER ---")

        print(ucs_result["traversal_order"])

        print("\n--- EXPLORED NODES ---")

        print(ucs_result["explored"])

    else:

        print("\nNo path found between the selected nodes.")


print("\n================================================")
print("          UCS TEST COMPLETED")
print("================================================")



# ===== Original notebook cell 7 =====


import heapq
import math

# Calculate heuristic distance from each node to the goal
def calculate_heuristic(node, goal):
    node_row = int(node[1])
    node_col = ord(node[2]) - ord('A')

    goal_row = int(goal[1])
    goal_col = ord(goal[2]) - ord('A')

    x1 = node_col * 1.2
    y1 = node_row * 1.2

    x2 = goal_col * 1.2
    y2 = goal_row * 1.2

    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)


# Reconstruct the path
def GBFS_actionSequence(parent, start, goal):
    path = []
    current = goal

    while current is not None:
        path.append(current)
        current = parent[current]

    path.reverse()
    return path


# Calculate actual distance of the returned path
def GBFS_pathCost(graph, path):
    total_cost = 0

    for i in range(len(path) - 1):
        current = path[i]
        next_node = path[i + 1]

        for connection in graph[current]:
            if connection["node"] == next_node:
                total_cost += connection["distance"]
                break

    return total_cost


# Greedy Best First Search
def GBFS(graph, start, goal):

    if start not in graph or goal not in graph:
        print("Start or goal node does not exist.")
        return None

    # Priority queue: (heuristic value, node)
    open_list = []

    start_h = calculate_heuristic(start, goal)
    heapq.heappush(open_list, (start_h, start))

    parent = {start: None}
    closed = set()
    traversal_order = []

    while open_list:

        h_value, current_node = heapq.heappop(open_list)

        if current_node in closed:
            continue

        closed.add(current_node)
        traversal_order.append(current_node)

        if current_node == goal:
            path = GBFS_actionSequence(parent, start, goal)
            total_cost = GBFS_pathCost(graph, path)

            return path, total_cost, traversal_order

        for connection in graph[current_node]:

            neighbour = connection["node"]

            if neighbour not in closed and neighbour not in parent:

                parent[neighbour] = current_node

                neighbour_h = calculate_heuristic(
                    neighbour, goal
                )

                heapq.heappush(
                    open_list,
                    (neighbour_h, neighbour)
                )

    return None, None, traversal_order


# Run Greedy Best First Search
start_node = DEPOT["node"]
goal_node = TRANSFER_STATION["node"]

gbfs_path, gbfs_cost, gbfs_traversal = GBFS(
    GRAPH, start_node, goal_node
)

print("GREEDY BEST FIRST SEARCH")
print("------------------------")

if gbfs_path is not None:
    print("Start Node:", start_node)
    print("Goal Node:", goal_node)
    print("Path:", " -> ".join(gbfs_path))
    print("Total Distance:", round(gbfs_cost, 2), "km")
    print("Nodes Expanded:", len(gbfs_traversal))
    print("Traversal Order:", gbfs_traversal)
else:
    print("No path found.")



# ===== Original notebook cell 8 =====


import heapq
import math

# Calculate Euclidean heuristic distance
def AStar_heuristic(node, goal):

    node_row = int(node[1])
    node_col = ord(node[2]) - ord('A')

    goal_row = int(goal[1])
    goal_col = ord(goal[2]) - ord('A')

    x1 = node_col * 1.2
    y1 = node_row * 1.2

    x2 = goal_col * 1.2
    y2 = goal_row * 1.2

    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)


# Reconstruct the final path
def AStar_actionSequence(parent, start, goal):

    path = []
    current = goal

    while current is not None:
        path.append(current)
        current = parent[current]

    path.reverse()
    return path


# Calculate actual road distance
def AStar_pathCost(graph, path):

    total_cost = 0

    for i in range(len(path) - 1):

        current = path[i]
        next_node = path[i + 1]

        for connection in graph[current]:

            if connection["node"] == next_node:
                total_cost += connection["distance"]
                break

    return total_cost


# A* Search Algorithm
def AStar(graph, start, goal):

    if start not in graph or goal not in graph:
        print("Start or goal node does not exist.")
        return None, None, []

    # Priority queue: (f, g, node)
    open_list = []

    start_h = AStar_heuristic(start, goal)

    heapq.heappush(open_list, (start_h, 0, start))

    parent = {start: None}
    best_g = {start: 0}

    closed = set()
    traversal_order = []

    while open_list:

        f_value, current_g, current_node = heapq.heappop(open_list)

        # Ignore outdated queue entries
        if current_g != best_g[current_node]:
            continue

        if current_node in closed:
            continue

        closed.add(current_node)
        traversal_order.append(current_node)

        if current_node == goal:

            path = AStar_actionSequence(
                parent, start, goal
            )

            total_cost = AStar_pathCost(graph, path)

            return path, total_cost, traversal_order

        for connection in graph[current_node]:

            neighbour = connection["node"]
            road_cost = connection["distance"]

            new_g = current_g + road_cost

            if neighbour not in best_g or new_g < best_g[neighbour]:

                best_g[neighbour] = new_g
                parent[neighbour] = current_node

                h_value = AStar_heuristic(
                    neighbour, goal
                )

                new_f = new_g + h_value

                heapq.heappush(
                    open_list,
                    (new_f, new_g, neighbour)
                )

                # Allow reconsideration if a better route is found
                if neighbour in closed:
                    closed.remove(neighbour)

    return None, None, traversal_order


# Run A* Search
start_node = DEPOT["node"]
goal_node = TRANSFER_STATION["node"]

astar_path, astar_cost, astar_traversal = AStar(
    GRAPH, start_node, goal_node
)

print("A* SEARCH")
print("---------")

if astar_path is not None:

    print("Start Node:", start_node)
    print("Goal Node:", goal_node)
    print("Path:", " -> ".join(astar_path))
    print("Total Distance:", round(astar_cost, 2), "km")
    print("Nodes Expanded:", len(astar_traversal))
    print("Traversal Order:", astar_traversal)

else:
    print("No path found.")



# ===== Original notebook cell 9 =====


# ==========================================
# MODULE 09: NEAREST NEIGHBOUR ALGORITHM
# ==========================================

# Step 1: Normalize collection bins
# Supports both dictionary and list formats

def prepare_collection_bins():

    remaining_bins = []

    if isinstance(COLLECTION_BINS, dict):

        for bin_id, bin_data in COLLECTION_BINS.items():

            bin_info = bin_data.copy()
            bin_info["bin_id"] = bin_id

            remaining_bins.append(bin_info)

    elif isinstance(COLLECTION_BINS, list):

        for bin_data in COLLECTION_BINS:

            bin_info = bin_data.copy()

            if "bin_id" not in bin_info:
                if "id" in bin_info:
                    bin_info["bin_id"] = bin_info["id"]
                elif "name" in bin_info:
                    bin_info["bin_id"] = bin_info["name"]

            remaining_bins.append(bin_info)

    else:
        raise TypeError("COLLECTION_BINS must be a dictionary or list.")

    return remaining_bins


# Step 2: Get the bin ID
def get_bin_id(bin_data):

    if "bin_id" in bin_data:
        return bin_data["bin_id"]

    if "id" in bin_data:
        return bin_data["id"]

    if "name" in bin_data:
        return bin_data["name"]

    return bin_data["node"]


# Step 3: Calculate road distance using A*
def get_road_distance(start, goal):

    path, distance, traversal = AStar(
        GRAPH, start, goal
    )

    if path is None:
        return None, None

    return path, distance


# Step 4: Nearest Neighbour Algorithm
def nearest_neighbour_route():

    remaining_bins = prepare_collection_bins()

    current_node = DEPOT["node"]

    visit_order = []
    complete_route = [current_node]
    route_legs = []

    total_distance = 0

    # Visit all collection bins
    while len(remaining_bins) > 0:

        nearest_bin = None
        nearest_path = None
        nearest_distance = float("inf")

        # Check every unvisited bin
        for bin_data in remaining_bins:

            bin_node = bin_data["node"]

            path, distance = get_road_distance(
                current_node, bin_node
            )

            if path is None:
                continue

            # Select the nearest bin
            if distance < nearest_distance:

                nearest_distance = distance
                nearest_bin = bin_data
                nearest_path = path

            # Break equal-distance ties by bin ID
            elif distance == nearest_distance:

                if get_bin_id(bin_data) < get_bin_id(nearest_bin):

                    nearest_distance = distance
                    nearest_bin = bin_data
                    nearest_path = path

        # Check whether a reachable bin was found
        if nearest_bin is None:

            print("Error: No reachable collection bin found.")
            return None

        # Save selected bin information
        bin_id = get_bin_id(nearest_bin)
        bin_node = nearest_bin["node"]

        visit_order.append(bin_id)

        route_legs.append({
            "from": current_node,
            "to": bin_node,
            "distance": nearest_distance,
            "path": nearest_path
        })

        # Add road path to complete route
        complete_route.extend(nearest_path[1:])

        total_distance += nearest_distance

        # Move truck to selected bin
        current_node = bin_node

        # Remove visited bin
        remaining_bins.remove(nearest_bin)

    # Step 5: Travel to transfer station
    transfer_node = TRANSFER_STATION["node"]

    final_path, final_distance = get_road_distance(
        current_node, transfer_node
    )

    if final_path is None:

        print("Error: Transfer station is unreachable.")
        return None

    route_legs.append({
        "from": current_node,
        "to": transfer_node,
        "distance": final_distance,
        "path": final_path
    })

    complete_route.extend(final_path[1:])

    total_distance += final_distance

    # Step 6: Return results
    return {
        "visit_order": visit_order,
        "complete_route": complete_route,
        "route_legs": route_legs,
        "total_distance": total_distance
    }


# ==========================================
# MODULE 09: RUN AND DISPLAY RESULTS
# ==========================================

print("NEAREST NEIGHBOUR BASELINE")
print("==========================")

nn_result = nearest_neighbour_route()

if nn_result is not None:

    print("Starting Depot:", DEPOT["node"])

    print("\nCollection Bin Visit Order:")
    print(" -> ".join(map(str, nn_result["visit_order"])))

    print("\nComplete Road Route:")
    print(" -> ".join(nn_result["complete_route"]))

    print("\nIndividual Route Distances:")

    for leg in nn_result["route_legs"]:

        print(
            leg["from"], "to", leg["to"],
            "=", round(leg["distance"], 2), "km"
        )

    print("\nFinal Destination:", TRANSFER_STATION["node"])

    print(
        "\nTotal Route Distance:",
        round(nn_result["total_distance"], 2),
        "km"
    )

    print("Total Bins Visited:", len(nn_result["visit_order"]))

    # Capacity validation
    total_waste = calculate_total_waste()
    truck_capacity = TRUCK["capacity_kg"]

    print("\nTRUCK CAPACITY CHECK")
    print("--------------------")
    print("Total Waste:", total_waste, "kg")
    print("Truck Capacity:", truck_capacity, "kg")

    if total_waste <= truck_capacity:
        print("Capacity Status: PASS")
    else:
        print("Capacity Status: FAIL")

else:
    print("Route generation failed.")



# ===== Original notebook cell 10 =====


# ==========================================
# MODULE 10: HILL CLIMBING SEARCH
# ==========================================

# Step 1: Prepare bin information

def get_hill_climbing_bins():

    bins = {}

    if isinstance(COLLECTION_BINS, dict):

        for bin_id, bin_data in COLLECTION_BINS.items():

            bins[bin_id] = bin_data.copy()

    elif isinstance(COLLECTION_BINS, list):

        for bin_data in COLLECTION_BINS:

            bin_info = bin_data.copy()

            if "bin_id" in bin_info:
                bin_id = bin_info["bin_id"]
            elif "id" in bin_info:
                bin_id = bin_info["id"]
            elif "name" in bin_info:
                bin_id = bin_info["name"]
            else:
                bin_id = bin_info["node"]

            bins[bin_id] = bin_info

    return bins


# Step 2: Store collection bin information
HC_BINS = get_hill_climbing_bins()


# Step 3: Calculate road distance using A*
HC_DISTANCE_CACHE = {}


def HC_get_distance(start, goal):

    key = (start, goal)

    if key in HC_DISTANCE_CACHE:
        return HC_DISTANCE_CACHE[key]

    path, distance, traversal = AStar(
        GRAPH, start, goal
    )

    if path is None:
        return float("inf")

    HC_DISTANCE_CACHE[key] = distance
    HC_DISTANCE_CACHE[(goal, start)] = distance

    return distance


# Step 4: Calculate total route distance
def HC_route_distance(route):

    total_distance = 0

    current_node = DEPOT["node"]

    for bin_id in route:

        next_node = HC_BINS[bin_id]["node"]

        distance = HC_get_distance(
            current_node, next_node
        )

        if distance == float("inf"):
            return float("inf")

        total_distance += distance
        current_node = next_node

    # Final journey to transfer station
    final_distance = HC_get_distance(
        current_node,
        TRANSFER_STATION["node"]
    )

    if final_distance == float("inf"):
        return float("inf")

    total_distance += final_distance

    return total_distance


# Step 5: Generate neighbouring routes
# Each neighbour is created by swapping two bins

def HC_generate_neighbours(route):

    neighbours = []

    for i in range(len(route)):

        for j in range(i + 1, len(route)):

            new_route = route.copy()

            new_route[i], new_route[j] = (
                new_route[j], new_route[i]
            )

            neighbours.append(new_route)

    return neighbours


# Step 6: Steepest-Ascent Hill Climbing
# Adapted for minimizing route distance

# Smallest distance difference (km) accepted as a real improvement.
MINIMUM_IMPROVEMENT = 1e-9

def hill_climbing(initial_route):

    current_route = initial_route.copy()

    current_distance = HC_route_distance(
        current_route
    )

    iteration = 0
    improvement_history = []

    while True:

        iteration += 1

        best_neighbour = current_route
        best_distance = current_distance

        neighbours = HC_generate_neighbours(
            current_route
        )

        # Evaluate all neighbouring routes
        for neighbour in neighbours:

            neighbour_distance = HC_route_distance(
                neighbour
            )

            # Accept a neighbour only if it is really shorter, not just
            # different because of floating-point rounding error.
            if neighbour_distance < best_distance - MINIMUM_IMPROVEMENT:

                best_distance = neighbour_distance
                best_neighbour = neighbour

        # Stop if no better neighbour exists
        if best_distance >= current_distance:
            break

        # Move to the best neighbouring route
        current_route = best_neighbour
        current_distance = best_distance

        improvement_history.append({
            "iteration": iteration,
            "distance": current_distance,
            "route": current_route.copy()
        })

    return {
        "best_route": current_route,
        "best_distance": current_distance,
        "iterations": iteration - 1,
        "history": improvement_history
    }


# ==========================================
# MODULE 10: RUN HILL CLIMBING
# ==========================================

print("HILL CLIMBING SEARCH")
print("====================")

# Check that Nearest Neighbour produced a route
if "nn_result" not in globals() or nn_result is None:

    print("Please run Module 09 successfully first.")

else:

    initial_route = nn_result["visit_order"]

    initial_distance = HC_route_distance(
        initial_route
    )

    hc_result = hill_climbing(initial_route)

    print("\nInitial Route:")
    print(" -> ".join(map(str, initial_route)))

    print(
        "Initial Distance:",
        round(initial_distance, 2), "km"
    )

    print("\nImprovement History:")

    for record in hc_result["history"]:

        print(
            "Iteration", record["iteration"],
            "| Distance:",
            round(record["distance"], 2), "km"
        )

    print("\nOptimized Collection Order:")
    print(" -> ".join(map(str, hc_result["best_route"])))

    print(
        "\nOptimized Distance:",
        round(hc_result["best_distance"], 2), "km"
    )

    print(
        "Iterations:",
        hc_result["iterations"]
    )

    improvement = initial_distance - hc_result["best_distance"]

    print(
        "\nDistance Saved:",
        round(improvement, 2), "km"
    )

    if initial_distance > 0:

        improvement_percentage = (
            improvement / initial_distance
        ) * 100

        print(
            "Distance Reduction:",
            round(improvement_percentage, 2), "%"
        )



# ===== Original notebook cell 11 =====


# ==========================================
# MODULE 11: A* + HILL CLIMBING INTEGRATION
# ==========================================

import time

# Step 1: Start the integrated optimizer
def run_smart_wastebin_optimizer():

    start_time = time.time()

    print("SMART WASTEBIN ROUTE OPTIMIZER")
    print("==============================")

    # Check required modules
    required_variables = [
        "GRAPH",
        "COLLECTION_BINS",
        "DEPOT",
        "TRANSFER_STATION",
        "TRUCK",
        "nn_result"
    ]

    for variable in required_variables:

        if variable not in globals():
            print("Missing required variable:", variable)
            return None

    if nn_result is None:
        print("Nearest Neighbour route is unavailable.")
        return None

    # Step 2: Check truck capacity
    total_waste = calculate_total_waste()
    truck_capacity = TRUCK["capacity_kg"]

    print("\nCAPACITY VALIDATION")
    print("-------------------")
    print("Total Waste:", total_waste, "kg")
    print("Truck Capacity:", truck_capacity, "kg")

    if total_waste > truck_capacity:
        print("Status: FAILED - Truck capacity exceeded.")
        return None

    print("Status: PASS")

    # Step 3: Get initial route from Nearest Neighbour
    initial_route = nn_result["visit_order"].copy()

    initial_distance = HC_route_distance(
        initial_route
    )

    print("\nINITIAL ROUTE")
    print("-------------")
    print(" -> ".join(map(str, initial_route)))
    print("Distance:", round(initial_distance, 2), "km")

    # Step 4: Apply Hill Climbing
    print("\nRUNNING HILL CLIMBING...")

    optimization_start = time.time()

    optimized_result = hill_climbing(
        initial_route
    )

    optimization_time = (
        time.time() - optimization_start
    )

    optimized_route = optimized_result["best_route"]
    optimized_distance = optimized_result["best_distance"]

    # Step 5: Reconstruct complete road route
    current_node = DEPOT["node"]

    complete_road_route = [current_node]
    final_route_legs = []

    for bin_id in optimized_route:

        next_node = HC_BINS[bin_id]["node"]

        path, distance, traversal = AStar(
            GRAPH, current_node, next_node
        )

        if path is None:
            print("Error: A* could not find a route.")
            return None

        complete_road_route.extend(path[1:])

        final_route_legs.append({
            "from": current_node,
            "to": next_node,
            "path": path,
            "distance": distance
        })

        current_node = next_node

    # Step 6: Connect final bin to transfer station
    transfer_node = TRANSFER_STATION["node"]

    path, distance, traversal = AStar(
        GRAPH, current_node, transfer_node
    )

    if path is None:
        print("Error: Transfer station is unreachable.")
        return None

    complete_road_route.extend(path[1:])

    final_route_legs.append({
        "from": current_node,
        "to": transfer_node,
        "path": path,
        "distance": distance
    })

    # Step 7: Calculate improvement
    distance_saved = initial_distance - optimized_distance

    if initial_distance > 0:

        reduction_percentage = (
            distance_saved / initial_distance
        ) * 100

    else:
        reduction_percentage = 0

    total_execution_time = time.time() - start_time

    # Step 8: Display final results
    print("\nOPTIMIZED COLLECTION ROUTE")
    print("==========================")

    print("\nCollection Bin Order:")
    print(" -> ".join(map(str, optimized_route)))

    print("\nComplete Road Route:")
    print(" -> ".join(complete_road_route))

    print("\nIndividual Road Paths:")

    for leg in final_route_legs:

        print(
            leg["from"], "to", leg["to"],
            "| Distance:",
            round(leg["distance"], 2), "km"
        )

    print("\nPERFORMANCE COMPARISON")
    print("======================")

    print(
        "Nearest Neighbour Distance:",
        round(initial_distance, 2), "km"
    )

    print(
        "Hill Climbing Distance:",
        round(optimized_distance, 2), "km"
    )

    print(
        "Distance Saved:",
        round(distance_saved, 2), "km"
    )

    print(
        "Distance Reduction:",
        round(reduction_percentage, 2), "%"
    )

    print(
        "Bins Covered:",
        len(optimized_route), "/", len(HC_BINS)
    )

    print(
        "Capacity Status:",
        "PASS" if total_waste <= truck_capacity else "FAIL"
    )

    print(
        "Optimization Time:",
        round(optimization_time, 6), "seconds"
    )

    print(
        "Total Execution Time:",
        round(total_execution_time, 6), "seconds"
    )

    # Step 9: Return complete results
    return {
        "initial_route": initial_route,
        "initial_distance": initial_distance,
        "optimized_route": optimized_route,
        "optimized_distance": optimized_distance,
        "complete_road_route": complete_road_route,
        "route_legs": final_route_legs,
        "distance_saved": distance_saved,
        "reduction_percentage": reduction_percentage,
        "bins_covered": len(optimized_route),
        "total_waste": total_waste,
        "capacity": truck_capacity,
        "optimization_time": optimization_time,
        "total_execution_time": total_execution_time
    }


# ==========================================
# RUN COMPLETE OPTIMIZER
# ==========================================

smart_wastebin_result = run_smart_wastebin_optimizer()



# ===== Original notebook cell 12 =====


# ==========================================
# MODULE 12: CAPACITY AND ROUTE VALIDATION
# ==========================================

# Step 1: Prepare bin information

def get_capacity_bin_data():

    bin_data = {}

    if isinstance(COLLECTION_BINS, dict):

        for bin_id, details in COLLECTION_BINS.items():

            bin_data[bin_id] = details

    elif isinstance(COLLECTION_BINS, list):

        for details in COLLECTION_BINS:

            if "bin_id" in details:
                bin_id = details["bin_id"]
            elif "id" in details:
                bin_id = details["id"]
            elif "name" in details:
                bin_id = details["name"]
            else:
                bin_id = details["node"]

            bin_data[bin_id] = details

    return bin_data


# Step 2: Calculate total assigned waste

def calculate_assigned_waste():

    bins = get_capacity_bin_data()

    total_waste = 0

    for bin_id in bins:

        details = bins[bin_id]

        if "waste_kg" in details:
            total_waste += details["waste_kg"]

        elif "waste" in details:
            total_waste += details["waste"]

        elif "quantity_kg" in details:
            total_waste += details["quantity_kg"]

        else:
            raise ValueError(
                "Waste quantity missing for bin: " + str(bin_id)
            )

    return total_waste


# Step 3: Validate truck capacity

def validate_truck_capacity():

    total_waste = calculate_assigned_waste()
    truck_capacity = TRUCK["capacity_kg"]

    remaining_capacity = truck_capacity - total_waste

    capacity_valid = (
        total_waste <= truck_capacity
    )

    return {
        "total_waste": total_waste,
        "truck_capacity": truck_capacity,
        "remaining_capacity": remaining_capacity,
        "is_valid": capacity_valid
    }


# Step 4: Validate collection route

def validate_collection_route(route):

    bins = get_capacity_bin_data()

    required_bins = set(bins.keys())
    visited_bins = set(route)

    # Check for duplicate visits
    has_duplicates = (
        len(route) != len(visited_bins)
    )

    # Check for invalid bin IDs
    invalid_bins = [
        bin_id for bin_id in route
        if bin_id not in required_bins
    ]

    # Check for missing bins
    missing_bins = (
        required_bins - visited_bins
    )

    coverage_valid = (
        not has_duplicates
        and len(invalid_bins) == 0
        and len(missing_bins) == 0
    )

    capacity_result = validate_truck_capacity()

    route_valid = (
        coverage_valid
        and capacity_result["is_valid"]
    )

    return {
        "coverage_valid": coverage_valid,
        "capacity_valid": capacity_result["is_valid"],
        "route_valid": route_valid,
        "total_bins": len(required_bins),
        "visited_bins": len(route),
        "missing_bins": list(missing_bins),
        "invalid_bins": invalid_bins,
        "has_duplicates": has_duplicates,
        "capacity": capacity_result
    }


# ==========================================
# MODULE 12: DISPLAY VALIDATION RESULTS
# ==========================================

capacity_result = validate_truck_capacity()

print("TRUCK CAPACITY VALIDATION")
print("=========================")

print(
    "Total Assigned Waste:",
    capacity_result["total_waste"], "kg"
)

print(
    "Truck Capacity:",
    capacity_result["truck_capacity"], "kg"
)

print(
    "Remaining Capacity:",
    capacity_result["remaining_capacity"], "kg"
)

if capacity_result["is_valid"]:
    print("Capacity Status: PASS")
else:
    print("Capacity Status: FAIL")


# Validate Nearest Neighbour route if available
if "nn_result" in globals() and nn_result is not None:

    route_validation = validate_collection_route(
        nn_result["visit_order"]
    )

    print("\nROUTE FEASIBILITY VALIDATION")
    print("============================")

    print(
        "Required Bins:",
        route_validation["total_bins"]
    )

    print(
        "Visited Bins:",
        route_validation["visited_bins"]
    )

    print(
        "Missing Bins:",
        route_validation["missing_bins"]
    )

    print(
        "Invalid Bins:",
        route_validation["invalid_bins"]
    )

    print(
        "Duplicate Visits:",
        route_validation["has_duplicates"]
    )

    print(
        "Coverage Status:",
        "PASS" if route_validation["coverage_valid"] else "FAIL"
    )

    print(
        "Overall Route Status:",
        "PASS" if route_validation["route_valid"] else "FAIL"
    )

else:

    print(
        "\nNearest Neighbour route not available."
    )
    print(
        "Capacity validation was completed independently."
    )



# ===== Original notebook cell 13 =====


# ==========================================
# MODULE 13: COMMON ALGORITHM INTERFACE
# ==========================================

# Step 1: Define algorithm categories

PATHFINDING_ALGORITHMS = [
    "BFS",
    "DFS",
    "IDDFS",
    "UCS",
    "Greedy Best First",
    "A*"
]

ROUTE_ALGORITHMS = [
    "Nearest Neighbour",
    "Hill Climbing"
]


# Step 2: Define algorithm information

ALGORITHM_INFO = {

    "BFS": {
        "category": "Pathfinding",
        "function": "BFS",
        "description": "Explores nodes level by level."
    },

    "DFS": {
        "category": "Pathfinding",
        "function": "DFS",
        "description": "Explores deeply before backtracking."
    },

    "IDDFS": {
        "category": "Pathfinding",
        "function": "IDDFS",
        "description": "Uses repeated depth-limited search."
    },

    "UCS": {
        "category": "Pathfinding",
        "function": "UCS",
        "description": "Selects the lowest accumulated path cost."
    },

    "Greedy Best First": {
        "category": "Pathfinding",
        "function": "GBFS",
        "description": "Selects nodes using heuristic distance."
    },

    "A*": {
        "category": "Pathfinding",
        "function": "AStar",
        "description": "Uses accumulated cost and heuristic."
    },

    "Nearest Neighbour": {
        "category": "Route Ordering",
        "function": "nearest_neighbour_route",
        "description": "Selects the nearest unvisited collection bin."
    },

    "Hill Climbing": {
        "category": "Route Ordering",
        "function": "hill_climbing",
        "description": "Improves a collection-bin visiting order."
    }
}


# Step 3: Display available algorithms

def display_available_algorithms():

    print("AVAILABLE ALGORITHMS")
    print("====================")

    for algorithm in ALGORITHM_INFO:

        information = ALGORITHM_INFO[algorithm]

        print("\nAlgorithm:", algorithm)
        print("Category:", information["category"])
        print("Description:", information["description"])


# Step 4: Validate user selections

def validate_algorithm_selection(
    algorithm_1=None,
    algorithm_2=None
):

    selected_algorithms = []

    if algorithm_1 is not None:
        selected_algorithms.append(algorithm_1)

    if algorithm_2 is not None:
        selected_algorithms.append(algorithm_2)

    if len(selected_algorithms) > 2:
        return False, "Maximum two algorithms can be selected."

    if len(set(selected_algorithms)) != len(selected_algorithms):
        return False, "Please select two different algorithms."

    for algorithm in selected_algorithms:

        if algorithm not in ALGORITHM_INFO:
            return False, "Invalid algorithm: " + str(algorithm)

    return True, "Selection is valid."


# Step 5: Common algorithm selection controller

def run_selected_algorithms(
    algorithm_1=None,
    algorithm_2=None
):

    valid, message = validate_algorithm_selection(
        algorithm_1,
        algorithm_2
    )

    if not valid:
        print("Selection Error:", message)
        return None

    selected_algorithms = []

    if algorithm_1 is not None:
        selected_algorithms.append(algorithm_1)

    if algorithm_2 is not None:
        selected_algorithms.append(algorithm_2)

    if len(selected_algorithms) == 0:

        print("No algorithm selected.")
        print("Dataset and road network remain available.")

        return {
            "selected": [],
            "results": {}
        }

    results = {}

    print("SELECTED ALGORITHMS")
    print("===================")

    for algorithm in selected_algorithms:

        information = ALGORITHM_INFO[algorithm]

        print("\n", algorithm)
        print("Category:", information["category"])
        print("Description:", information["description"])

        # Execute the selected algorithm according to its role

        if algorithm == "Nearest Neighbour":

            result = nearest_neighbour_route()

            results[algorithm] = result

        elif algorithm == "Hill Climbing":

            # Hill Climbing requires an initial route.
            # Use the Nearest Neighbour route as its starting point.

            initial_result = nearest_neighbour_route()

            if initial_result is None:

                results[algorithm] = None

            else:

                result = hill_climbing(
                    initial_result["visit_order"]
                )

                results[algorithm] = result

        else:

            # Pathfinding algorithms use the same start and goal.

            start_node = DEPOT["node"]
            goal_node = TRANSFER_STATION["node"]

            if algorithm == "BFS":

                result = BFS(
                    GRAPH, start_node, goal_node
                )

            elif algorithm == "DFS":

                result = DFS(
                    GRAPH, start_node, goal_node
                )

            elif algorithm == "IDDFS":

                result = IDDFS(
                    GRAPH, start_node, goal_node
                )

            elif algorithm == "UCS":

                result = UCS(
                    GRAPH, start_node, goal_node
                )

            elif algorithm == "Greedy Best First":

                result = GBFS(
                    GRAPH, start_node, goal_node
                )

            elif algorithm == "A*":

                result = AStar(
                    GRAPH, start_node, goal_node
                )

            results[algorithm] = result

    return {
        "selected": selected_algorithms,
        "results": results
    }


# ==========================================
# MODULE 13: TEST THE INTERFACE
# ==========================================

display_available_algorithms()

print("\nTEST 1: NO ALGORITHM")
test_1 = run_selected_algorithms()

print("\nTEST 2: A* ONLY")
test_2 = run_selected_algorithms("A*")

print("\nTEST 3: A* + HILL CLIMBING")
test_3 = run_selected_algorithms(
    "A*", "Hill Climbing"
)



# ===== Original notebook cell 14 =====

# MODULE 14: COMMON ROUTE EVALUATION ENGINE

def calculate_path_distance(path, graph):
    """Calculate the actual weighted road distance of a node path."""
    if path is None:
        return None

    total_distance = 0

    for i in range(len(path) - 1):
        current_node = path[i]
        next_node = path[i + 1]
        road_found = False

        if current_node not in graph:
            return None

        for connection in graph[current_node]:
            if connection["node"] == next_node:
                total_distance += connection["distance"]
                road_found = True
                break

        if not road_found:
            return None

    return total_distance


def calculate_route_distance(route_paths, graph):
    """
    Calculate total distance from a list of individual node paths.
    Each item in route_paths must be a path such as ['F1A', 'F1B'].
    """
    total_distance = 0

    for path in route_paths:
        distance = calculate_path_distance(path, graph)

        if distance is None:
            return None

        total_distance += distance

    return total_distance


def calculate_estimated_time(distance, average_speed=30):
    """Estimate travel time in minutes using the stated speed assumption."""
    if distance is None or average_speed <= 0:
        return None

    return (distance / average_speed) * 60


def calculate_distance_reduction(initial_distance, final_distance):
    """Calculate percentage distance reduction from a baseline."""
    if initial_distance is None or initial_distance <= 0:
        return 0

    return ((initial_distance - final_distance) / initial_distance) * 100


def evaluate_route(route, graph, total_waste, truck_capacity):
    """Evaluate a route using distance, time and capacity metrics."""
    route_distance = calculate_route_distance(route, graph)
    estimated_time = calculate_estimated_time(route_distance)

    return {
        "route_paths": route,
        "total_distance_km": route_distance,
        "estimated_time_minutes": estimated_time,
        "total_waste_kg": total_waste,
        "truck_capacity_kg": truck_capacity,
        "capacity_feasible": total_waste <= truck_capacity,
        "capacity_remaining_kg": truck_capacity - total_waste
    }


print("Common route evaluation functions are ready.")



# ===== Original notebook cell 15 =====

# MODULE 15: STANDARDIZED PATHFINDING RESULT INTERFACE

def run_raw_pathfinder(algorithm_name, start=None, goal=None):
    """Run one of the original pathfinding algorithms without changing it."""

    if start is None:
        start = COLLECTION_RUN["start_node"]

    if goal is None:
        goal = COLLECTION_RUN["end_node"]

    if algorithm_name == "BFS":
        return BFS(GRAPH, start, goal)

    elif algorithm_name == "DFS":
        return DFS(GRAPH, start, goal)

    elif algorithm_name == "IDDFS":
        return IDDFS(GRAPH, start, goal)

    elif algorithm_name == "UCS":
        return UCS(GRAPH, start, goal)

    elif algorithm_name == "Greedy Best First":
        return GBFS(GRAPH, start, goal)

    elif algorithm_name == "A*":
        return AStar(GRAPH, start, goal)

    raise ValueError("Unknown pathfinding algorithm: " + str(algorithm_name))


def normalize_pathfinding_result(algorithm_name, raw_result):
    """Convert the original algorithms' different outputs into one dictionary."""

    if raw_result is None:
        return None

    path = None
    traversal = []
    reported_cost = None
    extra_information = {}

    if algorithm_name in ["BFS", "DFS", "IDDFS", "UCS"]:

        path = raw_result.get("path")

        if algorithm_name in ["BFS", "DFS"]:
            traversal = raw_result.get("traversal_order", [])

        elif algorithm_name == "IDDFS":
            for depth_result in raw_result.get("depth_results", []):
                traversal.extend(depth_result.get("visited_order", []))
            extra_information["final_depth"] = raw_result.get("final_depth")

        elif algorithm_name == "UCS":
            traversal = raw_result.get("traversal_order", [])
            reported_cost = raw_result.get("total_cost")

        if algorithm_name == "BFS":
            extra_information["levels"] = raw_result.get("level", {})

    elif algorithm_name in ["Greedy Best First", "A*"]:
        path, reported_cost, traversal = raw_result

    else:
        raise ValueError("Unknown pathfinding algorithm: " + str(algorithm_name))

    actual_distance = calculate_path_distance(path, GRAPH) if path else None

    return {
        "algorithm": algorithm_name,
        "path": path,
        "distance_km": actual_distance,
        "reported_cost": reported_cost,
        "nodes_expanded": len(traversal),
        "traversal": traversal,
        "extra_information": extra_information
    }


def run_standardized_pathfinder(algorithm_name, start=None, goal=None):
    raw_result = run_raw_pathfinder(algorithm_name, start, goal)
    return normalize_pathfinding_result(algorithm_name, raw_result)


def test_standardized_pathfinders():
    algorithms = [
        "BFS", "DFS", "IDDFS", "UCS",
        "Greedy Best First", "A*"
    ]

    results = {}

    print("STANDARDIZED PATHFINDING TEST")
    print("=============================")

    for algorithm in algorithms:
        result = run_standardized_pathfinder(algorithm)

        if result is None:
            print(algorithm, ": no result")
            continue

        results[algorithm] = result

        print(
            algorithm,
            "| Distance:", result["distance_km"],
            "| Nodes expanded:", result["nodes_expanded"]
        )

    return results


standardized_pathfinding_results = test_standardized_pathfinders()



# ===== Original notebook cell 16 =====

# MODULE 16: INTERCHANGEABLE ROAD-COST ENGINE

ROAD_COST_CACHE = {}


def get_road_cost(start, goal, pathfinder="A*"):
    """
    Return a road path and its actual weighted distance.
    Any of the six lab pathfinding algorithms can be selected.
    """
    if start not in GRAPH or goal not in GRAPH:
        raise ValueError("Start or goal node does not exist in the graph.")

    if start == goal:
        return {
            "path": [start],
            "distance": 0,
            "reported_cost": 0,
            "nodes_expanded": 0,
            "pathfinder": pathfinder
        }

    cache_key = (start, goal, pathfinder)

    if cache_key in ROAD_COST_CACHE:
        return ROAD_COST_CACHE[cache_key]

    result = run_standardized_pathfinder(pathfinder, start, goal)

    if result is None or result["path"] is None:
        normalized = {
            "path": None,
            "distance": None,
            "reported_cost": None,
            "nodes_expanded": 0 if result is None else result["nodes_expanded"],
            "pathfinder": pathfinder
        }
    else:
        normalized = {
            "path": result["path"],
            "distance": result["distance_km"],
            "reported_cost": result["reported_cost"],
            "nodes_expanded": result["nodes_expanded"],
            "pathfinder": pathfinder
        }

    ROAD_COST_CACHE[cache_key] = normalized
    return normalized


def test_road_cost_engine():
    start = COLLECTION_RUN["start_node"]
    goal = COLLECTION_RUN["end_node"]

    print("ROAD-COST ENGINE TEST")
    print("---------------------")

    for algorithm in PATHFINDING_ALGORITHMS:
        result = get_road_cost(start, goal, algorithm)
        print(
            algorithm,
            "| Distance:", result["distance"],
            "| Nodes expanded:", result["nodes_expanded"]
        )


test_road_cost_engine()



# ===== Original notebook cell 17 =====


# MODULE 17: COLLECTION ROUTE COST CALCULATOR

def get_collection_bin_node(bin_id):
    """
    Get the road-network node assigned to a collection bin.
    Supports dictionary and list-based bin data.
    """

    if isinstance(COLLECTION_BINS, dict):

        bin_info = COLLECTION_BINS[bin_id]

        return bin_info["node"]

    else:

        for bin_info in COLLECTION_BINS:

            current_id = bin_info.get(
                "bin_id",
                bin_info.get("id", bin_info.get("name"))
            )

            if current_id == bin_id:
                return bin_info["node"]

    raise ValueError("Collection bin not found: " + str(bin_id))


def calculate_collection_route_cost(
    visit_order,
    pathfinder="A*"
):
    """
    Calculate the complete collection route distance.

    visit_order contains bin IDs, not road-network nodes.
    """

    start_node = COLLECTION_RUN["start_node"]
    end_node = COLLECTION_RUN["end_node"]

    # Build the sequence of road-network nodes
    route_nodes = [start_node]

    for bin_id in visit_order:
        route_nodes.append(get_collection_bin_node(bin_id))

    route_nodes.append(end_node)

    route_legs = []
    total_distance = 0
    total_nodes_expanded = 0

    # Calculate each individual road segment
    for i in range(len(route_nodes) - 1):

        current_node = route_nodes[i]
        next_node = route_nodes[i + 1]

        result = get_road_cost(
            current_node,
            next_node,
            pathfinder
        )

        if result["distance"] is None:
            raise ValueError(
                "No road path found between "
                + current_node + " and " + next_node
            )

        route_legs.append({
            "start": current_node,
            "destination": next_node,
            "path": result["path"],
            "distance": result["distance"],
            "nodes_expanded": result["nodes_expanded"]
        })

        total_distance += result["distance"]
        total_nodes_expanded += result["nodes_expanded"]

    return {
        "visit_order": visit_order,
        "route_nodes": route_nodes,
        "route_legs": route_legs,
        "total_distance": total_distance,
        "total_nodes_expanded": total_nodes_expanded,
        "pathfinder": pathfinder
    }


def display_collection_route(result):

    print("COLLECTION ROUTE RESULTS")
    print("------------------------")

    print("Bin Visit Order:", result["visit_order"])

    print("\nRoad Network Route:")
    print(" -> ".join(result["route_nodes"]))

    print("\nIndividual Route Legs:")

    for i, leg in enumerate(result["route_legs"], 1):

        print(
            str(i) + ".",
            leg["start"],
            "->",
            leg["destination"],
            "| Distance:",
            leg["distance"],
            "km"
        )

    print("\nTotal Route Distance:",
          result["total_distance"], "km")

    print("Pathfinding Algorithm:",
          result["pathfinder"])

    print("Total Nodes Expanded:",
          result["total_nodes_expanded"])


# TEST MODULE 17

test_bin_order = list(COLLECTION_BINS.keys()) \
    if isinstance(COLLECTION_BINS, dict) \
    else [
        bin_info.get(
            "bin_id",
            bin_info.get("id", bin_info.get("name"))
        )
        for bin_info in COLLECTION_BINS
    ]

test_collection_route = calculate_collection_route_cost(
    test_bin_order,
    "A*"
)

display_collection_route(test_collection_route)



# ===== Original notebook cell 18 =====

# MODULE 18: GENERALIZED ROUTE OPTIMIZATION ENGINE

def get_all_bin_ids():
    if isinstance(COLLECTION_BINS, dict):
        return list(COLLECTION_BINS.keys())

    bin_ids = []
    for bin_info in COLLECTION_BINS:
        bin_id = bin_info.get(
            "bin_id",
            bin_info.get("id", bin_info.get("name"))
        )
        bin_ids.append(bin_id)

    return bin_ids


def nearest_neighbour_optimizer(pathfinder="A*"):
    """
    Construct a collection route using Nearest Neighbour.
    Equal-distance ties are resolved by bin ID, matching Module 09.
    """
    unvisited_bins = get_all_bin_ids()
    current_node = COLLECTION_RUN["start_node"]
    visit_order = []

    while unvisited_bins:
        candidates = []

        for bin_id in unvisited_bins:
            bin_node = get_collection_bin_node(bin_id)
            road_result = get_road_cost(current_node, bin_node, pathfinder)
            distance = road_result["distance"]

            if distance is not None:
                candidates.append((distance, str(bin_id), bin_id))

        if not candidates:
            raise ValueError("Unable to reach the remaining collection bins.")

        # Sort by distance first, then bin ID for deterministic tie-breaking.
        candidates.sort(key=lambda item: (item[0], item[1]))
        nearest_bin = candidates[0][2]

        visit_order.append(nearest_bin)
        current_node = get_collection_bin_node(nearest_bin)
        unvisited_bins.remove(nearest_bin)

    route_result = calculate_collection_route_cost(visit_order, pathfinder)

    validation = validate_collection_route(visit_order)
    if not validation["route_valid"]:
        raise ValueError("Nearest Neighbour produced an invalid collection route.")

    return {
        "algorithm": "Nearest Neighbour",
        "pathfinder": pathfinder,
        "visit_order": visit_order,
        "route_result": route_result,
        "validation": validation
    }


def generate_route_neighbours(route):
    """Generate neighbouring routes by swapping two collection-bin positions."""
    neighbours = []

    for i in range(len(route)):
        for j in range(i + 1, len(route)):
            new_route = route.copy()
            new_route[i], new_route[j] = new_route[j], new_route[i]
            neighbours.append(new_route)

    return neighbours


# Smallest distance difference (km) accepted as a real improvement.
MINIMUM_IMPROVEMENT = 1e-9

def hill_climbing_optimizer(initial_route, pathfinder="A*"):
    """Use steepest-descent Hill Climbing to reduce collection-route distance."""
    current_route = initial_route.copy()
    current_result = calculate_collection_route_cost(current_route, pathfinder)
    current_distance = current_result["total_distance"]

    history = [current_distance]
    iterations = 0

    while True:
        best_route = current_route
        best_distance = current_distance

        for neighbour in generate_route_neighbours(current_route):
            neighbour_result = calculate_collection_route_cost(
                neighbour, pathfinder
            )
            neighbour_distance = neighbour_result["total_distance"]

            # Accept a neighbour only if it is really shorter, not just
            # different because of floating-point rounding error.
            if neighbour_distance < best_distance - MINIMUM_IMPROVEMENT:
                best_distance = neighbour_distance
                best_route = neighbour

        if best_distance >= current_distance:
            break

        current_route = best_route
        current_distance = best_distance
        iterations += 1
        history.append(current_distance)

    final_result = calculate_collection_route_cost(current_route, pathfinder)
    validation = validate_collection_route(current_route)

    if not validation["route_valid"]:
        raise ValueError("Hill Climbing produced an invalid collection route.")

    return {
        "algorithm": "Hill Climbing",
        "pathfinder": pathfinder,
        "initial_route": initial_route.copy(),
        "optimized_route": current_route,
        "initial_distance": history[0],
        "optimized_distance": current_distance,
        "iterations": iterations,
        "history": history,
        "route_result": final_result,
        "validation": validation
    }


print("Generalized route optimization engine is ready.")



# ===== Original notebook cell 19 =====


# MODULE 19: ALGORITHM PERFORMANCE COMPARISON

import time


def run_algorithm_comparison():

    comparison_results = {}

    # --------------------------------
    # TEST 1: NEAREST NEIGHBOUR
    # --------------------------------

    start_time = time.time()

    nn_result = nearest_neighbour_optimizer("A*")

    nn_execution_time = time.time() - start_time

    nn_distance = nn_result["route_result"]["total_distance"]

    comparison_results["Nearest Neighbour"] = {
        "route": nn_result["visit_order"],
        "distance": nn_distance,
        "execution_time": nn_execution_time
    }

    # --------------------------------
    # TEST 2: HILL CLIMBING
    # --------------------------------

    start_time = time.time()

    hc_result = hill_climbing_optimizer(
        nn_result["visit_order"],
        "A*"
    )

    hc_execution_time = time.time() - start_time

    hc_distance = hc_result["optimized_distance"]

    comparison_results["Hill Climbing"] = {
        "route": hc_result["optimized_route"],
        "distance": hc_distance,
        "execution_time": hc_execution_time,
        "iterations": hc_result["iterations"]
    }

    # --------------------------------
    # COMMON EVALUATION
    # --------------------------------

    total_waste = calculate_total_waste()

    capacity_result = validate_truck_capacity()

    capacity_feasible = capacity_result["is_valid"]

    required_bins = get_all_bin_ids()

    for algorithm in comparison_results:

        route = comparison_results[algorithm]["route"]

        comparison_results[algorithm]["bins_covered"] = len(
            set(route).intersection(set(required_bins))
        )

        comparison_results[algorithm]["estimated_time"] = (
            comparison_results[algorithm]["distance"] / 30
        ) * 60

        comparison_results[algorithm]["capacity_feasible"] = (
            capacity_feasible
        )

    # --------------------------------
    # DISTANCE IMPROVEMENT
    # --------------------------------

    distance_saved = nn_distance - hc_distance

    improvement = calculate_distance_reduction(
        nn_distance,
        hc_distance
    )

    print("ALGORITHM PERFORMANCE COMPARISON")
    print("--------------------------------")

    for algorithm, result in comparison_results.items():

        print("\nAlgorithm:", algorithm)
        print("Visit Order:", result["route"])
        print("Route Distance:", result["distance"], "km")
        print(
            "Estimated Travel Time:",
            round(result["estimated_time"], 2),
            "minutes"
        )
        print(
            "Execution Time:",
            round(result["execution_time"], 6),
            "seconds"
        )
        print("Bins Covered:", result["bins_covered"])
        print("Capacity Feasible:", result["capacity_feasible"])

        if algorithm == "Hill Climbing":
            print("Iterations:", result["iterations"])

    print("\nOVERALL COMPARISON")
    print("------------------")
    print("Total Waste:", total_waste, "kg")
    print("Distance Saved:", round(distance_saved, 2), "km")
    print("Distance Reduction:", round(improvement, 2), "%")

    if hc_distance < nn_distance:
        print("Hill Climbing improved the initial route.")

    elif hc_distance == nn_distance:
        print("Hill Climbing found no shorter route.")

    else:
        print("The optimized route is longer; investigate the results.")

    return comparison_results


# RUN MODULE 19

algorithm_comparison = run_algorithm_comparison()



# ===== Original notebook cell 20 =====


# MODULE 20: PATHFINDING ALGORITHM COMPARISON

import time


def compare_pathfinding_algorithms():

    algorithms = [
        "BFS",
        "DFS",
        "IDDFS",
        "UCS",
        "Greedy Best First",
        "A*"
    ]

    start_node = COLLECTION_RUN["start_node"]
    goal_node = COLLECTION_RUN["end_node"]

    results = {}

    print("PATHFINDING ALGORITHM COMPARISON")
    print("--------------------------------")
    print("Start:", start_node)
    print("Goal:", goal_node)

    for algorithm in algorithms:

        print("\nRunning:", algorithm)

        try:
            start_time = time.time()

            result = run_standardized_pathfinder(algorithm)

            execution_time = time.time() - start_time

            if result is None:
                print("No result returned.")
                continue

            results[algorithm] = {
                "path": result["path"],
                "distance": result["distance_km"],
                "nodes_expanded": result["nodes_expanded"],
                "execution_time": execution_time
            }

            print("Path:", result["path"])
            print("Distance:", result["distance_km"], "km")
            print("Nodes Expanded:", result["nodes_expanded"])
            print("Execution Time:", round(execution_time, 6), "seconds")

        except Exception as error:
            print("Could not run", algorithm)
            print("Reason:", error)

    return results


# RUN COMPARISON

pathfinding_comparison = compare_pathfinding_algorithms()


# DISPLAY COMPARISON TABLE

print("\nFINAL PATHFINDING COMPARISON")
print("=" * 90)

print(
    "{:<23} {:<18} {:<18} {:<18}".format(
        "Algorithm",
        "Distance (km)",
        "Nodes Expanded",
        "Time (seconds)"
    )
)

print("-" * 90)

for algorithm, result in pathfinding_comparison.items():

    print(
        "{:<23} {:<18} {:<18} {:<18}".format(
            algorithm,
            str(result["distance"]),
            str(result["nodes_expanded"]),
            str(round(result["execution_time"], 6))
        )
    )



# ===== Original notebook cell 21 =====

# MODULE 21: FINAL BACKEND ALGORITHM SELECTION CONTROLLER

PATHFINDING_ALGORITHMS = [
    "BFS", "DFS", "IDDFS", "UCS", "Greedy Best First", "A*"
]

ROUTE_ORDERING_ALGORITHMS = [
    "Nearest Neighbour", "Hill Climbing"
]

ALL_ALGORITHMS = PATHFINDING_ALGORITHMS + ROUTE_ORDERING_ALGORITHMS


def get_algorithm_category(algorithm):
    if algorithm in PATHFINDING_ALGORITHMS:
        return "Pathfinding"
    if algorithm in ROUTE_ORDERING_ALGORITHMS:
        return "Route Ordering"
    return None


def execute_one_algorithm(algorithm, pathfinder="A*"):
    """Execute one algorithm and return a consistent result dictionary."""

    category = get_algorithm_category(algorithm)

    if category == "Pathfinding":
        return run_standardized_pathfinder(algorithm)

    if algorithm == "Nearest Neighbour":
        return nearest_neighbour_optimizer(pathfinder)

    if algorithm == "Hill Climbing":
        initial_result = nearest_neighbour_optimizer(pathfinder)
        return hill_climbing_optimizer(
            initial_result["visit_order"],
            pathfinder
        )

    raise ValueError("Invalid algorithm: " + str(algorithm))


def execute_algorithm_selection(algorithm_1=None, algorithm_2=None):
    """
    Execute zero, one or two algorithms.

    A selected pathfinder + route-ordering pair is integrated:
    the selected pathfinder calculates road legs for the route algorithm.

    Two algorithms from the same category are run independently.
    A route-ordering algorithm selected alone uses A* as its supporting
    road-cost engine.
    """

    selected = [
        algorithm for algorithm in [algorithm_1, algorithm_2]
        if algorithm is not None
    ]

    if len(selected) > 2:
        raise ValueError("Maximum two algorithms can be selected.")

    if len(selected) != len(set(selected)):
        raise ValueError("Select two different algorithms.")

    for algorithm in selected:
        if algorithm not in ALL_ALGORITHMS:
            raise ValueError("Invalid algorithm: " + str(algorithm))

    if not selected:
        return {
            "selected": [],
            "results": {},
            "selection_type": "No algorithms selected"
        }

    category_1 = get_algorithm_category(selected[0])
    category_2 = get_algorithm_category(selected[1]) if len(selected) == 2 else None

    integrated_pathfinder = None
    integrated_route_algorithm = None

    if len(selected) == 2 and category_1 != category_2:
        if category_1 == "Pathfinding":
            integrated_pathfinder = selected[0]
            integrated_route_algorithm = selected[1]
        else:
            integrated_pathfinder = selected[1]
            integrated_route_algorithm = selected[0]

    results = {}

    for algorithm in selected:
        if algorithm == integrated_route_algorithm:
            results[algorithm] = execute_one_algorithm(
                algorithm,
                integrated_pathfinder
            )
        elif get_algorithm_category(algorithm) == "Route Ordering":
            # A route optimizer alone uses A* as its fixed supporting pathfinder.
            results[algorithm] = execute_one_algorithm(algorithm, "A*")
        else:
            results[algorithm] = execute_one_algorithm(algorithm)

    if integrated_pathfinder:
        selection_type = (
            "Integrated: " + integrated_pathfinder
            + " + " + integrated_route_algorithm
        )
    elif len(selected) == 2:
        selection_type = "Independent comparison: same algorithm category"
    else:
        selection_type = "Single algorithm"

    return {
        "selected": selected,
        "results": results,
        "selection_type": selection_type,
        "supporting_pathfinder": integrated_pathfinder or (
            "A*" if any(get_algorithm_category(a) == "Route Ordering" for a in selected)
            else None
        )
    }


print("Final backend algorithm controller is ready.")



# ===== Original notebook cell 22 =====

# FINAL BACKEND VERIFICATION BEFORE STREAMLIT

print("SMART WASTEBIN BACKEND VERIFICATION")
print("===================================")

# 1. Dataset and capacity
capacity_check = validate_truck_capacity()
print("\nDataset bins:", len(get_all_bin_ids()))
print("Total waste:", capacity_check["total_waste"], "kg")
print("Truck capacity:", capacity_check["truck_capacity"], "kg")
print("Capacity feasible:", capacity_check["is_valid"])

# 2. Original proposed integration
print("\nPROPOSED A* + HILL CLIMBING INTEGRATION")
proposed_result = run_smart_wastebin_optimizer()
print("Initial distance:", round(proposed_result["initial_distance"], 2), "km")
print("Optimized distance:", round(proposed_result["optimized_distance"], 2), "km")
print("Distance reduction:", round(proposed_result["reduction_percentage"], 2), "%")
print("Bins covered:", proposed_result["bins_covered"])

# 3. Generalized engine consistency check
print("\nGENERALIZED A* + HILL CLIMBING")
generalized_nn = nearest_neighbour_optimizer("A*")
generalized_hc = hill_climbing_optimizer(
    generalized_nn["visit_order"], "A*"
)
print("Nearest Neighbour distance:",
      round(generalized_nn["route_result"]["total_distance"], 2), "km")
print("Hill Climbing distance:",
      round(generalized_hc["optimized_distance"], 2), "km")

# 4. Selection controller
print("\nSELECTION CONTROLLER")
controller_result = execute_algorithm_selection("A*", "Hill Climbing")
print("Selection:", controller_result["selection_type"])
print("Returned algorithms:", controller_result["selected"])

# 5. Route validity
route_check = validate_collection_route(
    generalized_hc["optimized_route"]
)
print("Optimized route valid:", route_check["route_valid"])

print("\nBACKEND VERIFICATION CELL COMPLETED")

