# Function 1: Generate all subsets recursively
def generate_subsets(arr, index=0, current=[]):
    if index == len(arr):
        return [current]  # return a single subset as a list
    # Include current element
    incl = generate_subsets(arr, index + 1, current + [arr[index]])
    # Exclude current element
    excl = generate_subsets(arr, index + 1, current)
    return incl + excl

# Function 2: Calculate sum of a list recursively
def subset_sum(subset, index=0):
    if index == len(subset):
        return 0
    return subset[index] + subset_sum(subset, index + 1)

# Function 3: Filter subsets with even sum
def filter_even_sum_subsets(subsets):
    even_subsets = []
    for s in subsets:
        if subset_sum(s) % 2 == 0:
            even_subsets.append(s)
    return even_subsets

# Example usage
my_list = [1, 2, 3]
all_subsets = generate_subsets(my_list)
even_subsets = filter_even_sum_subsets(all_subsets)

print("All subsets:")
print(all_subsets)
print("\nSubsets with even sum:")
print(even_subsets)
