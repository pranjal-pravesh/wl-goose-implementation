#ifndef FEATURES_ATOM_GENERATOR_H
#define FEATURES_ATOM_GENERATOR_H

#include "../feature_generator.h"
#include "../task_proxy.h"

#include <feature_generator/features.hpp>
#include <planning/atom.hpp>
#include <planning/predicate.hpp>
#include <planning/problem.hpp>
#include <planning/state.hpp>

#include <map>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace features {
class AtomGenerator : public FeatureGenerator {
    std::set<StateFeature> collected_features;
public:
    AtomGenerator(const std::shared_ptr<AbstractTask> &transform);
    ~AtomGenerator();
    Generator<StateFeature> compute_features(const State &state);
};
} // namespace features

#endif
