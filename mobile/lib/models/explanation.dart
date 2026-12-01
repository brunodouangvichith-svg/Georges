/// Miroir de `api/schemas.py:ExplanationResponse`.
class Explanation {
  final String explanation;

  Explanation({required this.explanation});

  factory Explanation.fromJson(Map<String, dynamic> json) => Explanation(
        explanation: json['explanation'] as String,
      );
}
