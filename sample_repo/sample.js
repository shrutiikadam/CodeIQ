// utils/math_utils.js
function add(a, b) {
    return a + b;
}

function multiply(a, b) {
    return a * b;
}

// services/calc_service.js
function calculateSumAndProduct(x, y) {
    let sum = add(x, y);
    let product = multiply(x, y);
    return { sum, product };
}

// main.js
function main() {
    let result = calculateSumAndProduct(3, 5);
    console.log("Sum:", result.sum);
    console.log("Product:", result.product);
}

// Start execution
main();
